"""
FastAPI backend for the Copilot usage dashboard.

Run:  uvicorn main:app --reload --port 8000

Auth is disabled for now: all data is scoped to a single fixed user.
"""
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

import db
import pricing
import billing
from github_models import chat_completion, GitHubModelsError

load_dotenv()
db.init_db()

# Auth removed for now — everything is attributed to this single user.
DEFAULT_USER = "default"

app = FastAPI(title="Copilot Usage Dashboard API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------- chat (logs usage) ----------------
class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    session_id: str
    model: str = "openai/gpt-4o-mini"
    messages: list[Message]
    temperature: float | None = None
    max_tokens: int | None = None


@app.post("/api/chat")
def chat(req: ChatRequest):
    user = DEFAULT_USER
    params = {}
    if req.temperature is not None:
        params["temperature"] = req.temperature
    if req.max_tokens is not None:
        params["max_tokens"] = req.max_tokens
    try:
        text, usage, latency = chat_completion(
            req.model, [m.model_dump() for m in req.messages], **params
        )
    except GitHubModelsError as e:
        db.log_request(user, req.session_id, req.model, 0, 0, 0.0, status="error")
        raise HTTPException(status_code=502, detail=str(e))

    credits = pricing.estimate_credits(
        req.model, usage["prompt_tokens"], usage["completion_tokens"]
    )
    db.log_request(
        user, req.session_id, req.model,
        usage["prompt_tokens"], usage["completion_tokens"],
        credits, latency_ms=latency,
    )
    return {"reply": text, "usage": usage, "credits": credits, "latency_ms": latency}


# ---------------- metrics ----------------
@app.get("/api/metrics/summary")
def metrics_summary():
    return db.summary(DEFAULT_USER)


@app.get("/api/metrics/by-model")
def metrics_by_model():
    return db.by_model(DEFAULT_USER)


@app.get("/api/metrics/daily")
def metrics_daily(days: int = 14):
    return db.daily_usage(DEFAULT_USER, days)


@app.get("/api/sessions")
def sessions():
    return db.by_session(DEFAULT_USER)


@app.get("/api/activity")
def activity(limit: int = 25):
    return db.recent(DEFAULT_USER, limit)


@app.get("/api/credits")
def credits():
    used = db.summary(DEFAULT_USER)["credits"]
    budget = billing.BUDGET_CREDITS  # treated as a per-user allowance
    remaining = (budget - used) if budget else None
    return {
        "budget": budget or None,
        "used": round(used, 4),
        "remaining": round(remaining, 4) if remaining is not None else None,
        "source": "per_user_log",
    }


@app.get("/api/health")
def health():
    return {"ok": True}
