import os, json
from fastapi import FastAPI, UploadFile, File
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL = "gemini-2.5-flash"

app = FastAPI(title="AI Code Reviewer")

SEVERITY = ["critical", "major", "minor", "nit"]

SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "line": {"type": "integer"},
                    "severity": {"type": "string", "enum": SEVERITY},
                    "category": {
                        "type": "string",
                        "enum": ["bug", "security", "performance", "readability", "style"],
                    },
                    "issue": {"type": "string"},
                    "fix": {"type": "string"},
                },
                "required": ["line", "severity", "category", "issue", "fix"],
            },
        },
    },
    "required": ["summary", "findings"],
}

SYSTEM = """You are a senior engineer reviewing a pull request.
Cite the exact line number shown in the numbered source.
Be specific: 'this is O(n^2) because of the nested scan on line 12', not 'consider performance'.
Do not report style opinions as bugs. If the code is fine, return an empty findings list.
Every finding needs a concrete fix, not 'refactor this'."""


def number_lines(src: str) -> str:
    return "\n".join(f"{i:4d} | {l}" for i, l in enumerate(src.splitlines(), 1))


class Code(BaseModel):
    source: str
    language: str = "python"


def review_source(source: str, language: str):
    if not source.strip():
        return {"summary": "Nothing to review.", "findings": []}

    prompt = f"Review this {language} code.\n\n{number_lines(source)}"
    resp = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM,
            temperature=0.2,
            response_mime_type="application/json",
            response_schema=SCHEMA,
        ),
    )
    data = json.loads(resp.text)
    data["findings"].sort(key=lambda f: SEVERITY.index(f["severity"]))
    data["lines"] = len(source.splitlines())
    return data


@app.post("/api/review")
def review(body: Code):
    return review_source(body.source, body.language)


@app.post("/api/review-file")
async def review_file(file: UploadFile = File(...)):
    src = (await file.read()).decode("utf-8", errors="replace")
    ext = (file.filename or "").rsplit(".", 1)[-1]
    lang = {"py": "python", "js": "javascript", "ts": "typescript",
            "java": "java", "go": "go", "rs": "rust"}.get(ext, ext or "python")
    return review_source(src, lang)


app.mount("/", StaticFiles(directory="static", html=True), name="static")
