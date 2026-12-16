"""Part 2, Backend API: receives requests and calls the other parts in order."""
import time

from fastapi import FastAPI, Header, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from ai import ask_gemini, build_contents
from database import latest_logs, save_log, usage_stats
from monitoring import health_report
from security import ALLOWED_ORIGINS, check_rate, require_admin

app = FastAPI(title="CloudMate API")
app.add_middleware(CORSMiddleware, allow_origins=ALLOWED_ORIGINS, allow_methods=["*"], allow_headers=["*"])


class Turn(BaseModel):
    role: str  # "user" or "bot"
    text: str


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[Turn] = Field(default=[], max_length=40)
    session_id: str | None = Field(default=None, max_length=100)


@app.api_route("/", methods=["GET", "HEAD"])
def home():
    return {"status": "ok"}


@app.get("/health")
def health():
    return health_report()


@app.post("/chat")
def chat(body: ChatIn, request: Request):
    check_rate(request)

    start = time.time()
    reply, model = ask_gemini(build_contents(body.history, body.message))
    gemini_ms = int((time.time() - start) * 1000)

    start = time.time()
    saved = save_log(body.session_id, body.message, reply, model, gemini_ms)
    db_ms = int((time.time() - start) * 1000)

    return {"reply": reply, "model": model, "gemini_ms": gemini_ms, "db_ms": db_ms, "saved": saved}


@app.get("/admin/logs")
def admin_logs(limit: int = Query(50, ge=1, le=200), x_admin_token: str = Header(default="")):
    require_admin(x_admin_token)
    return latest_logs(limit)


@app.get("/admin/stats")
def admin_stats(x_admin_token: str = Header(default="")):
    require_admin(x_admin_token)
    return usage_stats()
