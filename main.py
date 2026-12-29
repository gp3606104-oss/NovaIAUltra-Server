import os
from typing import Optional
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="Nova IA Ultra Server", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict to your app's domain before production.
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=20000)
    provider: str = "auto"  # auto | gemini | openai | claude
    system: Optional[str] = "You are Nova IA Ultra, a helpful multilingual assistant."
    history: list[dict] = Field(default_factory=list)

PROVIDERS = ("gemini", "openai", "claude")

async def call_gemini(message: str, system: str, history: list[dict]) -> str:
    key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    if not key:
        raise RuntimeError("GEMINI_API_KEY is not configured")
    contents = []
    for item in history[-20:]:
        role = "model" if item.get("role") == "assistant" else "user"
        content = item.get("content", "")
        if content:
            contents.append({"role": role, "parts": [{"text": str(content)}]})
    contents.append({"role": "user", "parts": [{"text": message}]})
    payload = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.7},
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(url, params={"key": key}, json=payload)
        response.raise_for_status()
        data = response.json()
    return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])

async def call_openai(message: str, system: str, history: list[dict]) -> str:
    key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
    if not key:
        raise RuntimeError("OPENAI_API_KEY is not configured")
    messages = [{"role": "system", "content": system}]
    for item in history[-20:]:
        role = item.get("role")
        if role in ("user", "assistant") and item.get("content"):
            messages.append({"role": role, "content": str(item["content"])})
    messages.append({"role": "user", "content": message})
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={"model": model, "messages": messages, "temperature": 0.7},
        )
        response.raise_for_status()
        data = response.json()
    return data["choices"][0]["message"]["content"]

async def call_claude(message: str, system: str, history: list[dict]) -> str:
    key = os.getenv("ANTHROPIC_API_KEY")
    model = os.getenv("CLAUDE_MODEL", "claude-3-5-haiku-latest")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY is not configured")
    messages = []
    for item in history[-20:]:
        role = item.get("role")
        if role in ("user", "assistant") and item.get("content"):
            messages.append({"role": role, "content": str(item["content"])})
    messages.append({"role": "user", "content": message})
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={"model": model, "max_tokens": 2048, "system": system, "messages": messages},
        )
        response.raise_for_status()
        data = response.json()
    return "".join(block.get("text", "") for block in data.get("content", []) if block.get("type") == "text")

CALLERS = {
    "gemini": call_gemini,
    "openai": call_openai,
    "claude": call_claude,
}

@app.get("/")
async def root():
    return {"name": "Nova IA Ultra Server", "status": "online"}

@app.get("/health")
async def health():
    return {"ok": True, "configured": {
        "gemini": bool(os.getenv("GEMINI_API_KEY")),
        "openai": bool(os.getenv("OPENAI_API_KEY")),
        "claude": bool(os.getenv("ANTHROPIC_API_KEY")),
    }}

@app.post("/chat")
async def chat(req: ChatRequest):
    selected = req.provider.lower()
    if selected not in ("auto", *PROVIDERS):
        raise HTTPException(status_code=400, detail="provider must be auto, gemini, openai, or claude")
    order = list(PROVIDERS) if selected == "auto" else [selected] + [p for p in PROVIDERS if p != selected]
    errors = []
    for provider in order:
        try:
            answer = await CALLERS[provider](req.message, req.system or "", req.history)
            return {"provider": provider, "answer": answer}
        except Exception as exc:
            errors.append(f"{provider}: {str(exc)[:300]}")
    raise HTTPException(status_code=502, detail={"message": "All configured providers failed", "errors": errors})
