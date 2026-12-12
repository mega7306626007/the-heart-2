"""
Mwesh poem-continuation backend.

One endpoint: POST /continue
Request:  {"history": ["line 1", "line 2", ...]}
Response: {"line": "..."}

This matches exactly what mwesh-site/script.js's generateNextLine() calls.
Uses the Anthropic API (swap the `call_model` function if you'd rather use
OpenAI or another provider — everything else stays the same).

Run locally:
    pip install -r requirements.txt
    export ANTHROPIC_API_KEY=sk-...
    uvicorn main:app --reload --port 8000

Then set CONTINUE_API_URL in script.js to http://localhost:8000/continue
for local testing, or your deployed URL in production.
"""

import os
import re
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import anthropic

from voice_prompt import SYSTEM_PROMPT

app = FastAPI(title="Mwesh poem continuation")

# Lock this down to your real site's domain before going live —
# "*" is fine for local testing only.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST"],
    allow_headers=["*"],
)

# Created only when the key is set, so the site still loads without it.
# Without a key, /continue returns an empty line and script.js uses its
# local fallback for "Write with me".
_api_key = os.environ.get("ANTHROPIC_API_KEY")
client = anthropic.Anthropic(api_key=_api_key) if _api_key else None

# Very small, cheap first line of defense before anything hits the model.
# This is not a substitute for the model's own judgment (the system prompt
# already tells it to steer away from harmful content) — it's just a fast
# reject for the obvious cases.
BLOCKED_PATTERNS = [
    r"\bkill\s+yourself\b",
    r"\bchild\s+porn",
]

class ContinueRequest(BaseModel):
    history: list[str]

class ContinueResponse(BaseModel):
    line: str

def is_blocked(text: str) -> bool:
    lowered = text.lower()
    return any(re.search(p, lowered) for p in BLOCKED_PATTERNS)

def call_model(history: list[str]) -> str:
    if client is None:
        raise RuntimeError("ANTHROPIC_API_KEY is not set")
    conversation = "\n".join(history[-12:])  # keep the prompt small and cheap
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=120,
        system=SYSTEM_PROMPT,
        messages=[
            {"role": "user", "content": f"Continue this poem:\n\n{conversation}"}
        ],
    )
    return "".join(block.text for block in response.content if block.type == "text").strip()

@app.post("/continue", response_model=ContinueResponse)
def continue_poem(req: ContinueRequest) -> ContinueResponse:
    history = [h for h in req.history if h and h.strip()][-12:]

    if not history or any(is_blocked(line) for line in history):
        return ContinueResponse(line="")

    try:
        line = call_model(history)
    except Exception:
        return ContinueResponse(line="")

    if is_blocked(line):
        return ContinueResponse(line="")

    return ContinueResponse(line=line)

@app.get("/health")
def health():
    return {"status": "ok"}


# ---------- the website itself ----------
# Vercel runs this file for every request, so it also serves the static
# site (index.html, styles, script, poems.json, recordings in audio/).
# Only these file types are served; the Python files are not.
SITE_DIR = Path(__file__).resolve().parent
SITE_TYPES = {".html", ".css", ".js", ".json", ".svg", ".png", ".jpg", ".jpeg",
              ".webp", ".ico", ".mp3", ".m4a", ".ogg", ".wav"}

@app.get("/")
def home():
    return FileResponse(SITE_DIR / "index.html")

@app.get("/{path:path}")
def site_file(path: str):
    target = (SITE_DIR / path).resolve()
    if (SITE_DIR not in target.parents
            or any(part.startswith(".") for part in target.relative_to(SITE_DIR).parts)
            or target.suffix.lower() not in SITE_TYPES
            or not target.is_file()):
        raise HTTPException(status_code=404)
    return FileResponse(target)
