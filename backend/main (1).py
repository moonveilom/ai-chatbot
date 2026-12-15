import hmac
import os
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

import requests
from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from supabase import create_client

# ---------- Configuration (environment variables) ----------
GEMINI_KEY = os.environ["GEMINI_API_KEY"]
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
# If the main model is busy, over its limit or unavailable, the next one is tried
MODELS = list(dict.fromkeys([GEMINI_MODEL, "gemini-3.5-flash-lite", "gemini-3.8-flash"]))
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")
# A trailing "/" would break CORS, so it is removed
ALLOWED_ORIGINS = [
    o.strip().rstrip("/") for o in os.environ.get("ALLOWED_ORIGINS", "*").split(",") if o.strip()
]
RATE_LIMIT = int(os.environ.get("RATE_LIMIT_PER_MIN", "60"))
BAKU = timezone(timedelta(hours=4))
DEADLINE = 60  # seconds one question may spend waiting for Gemini

SYSTEM_PROMPT = os.environ.get("SYSTEM_PROMPT") or (
    "You are Cirro, a friendly assistant built by students for a cloud computing course. "
    "Always reply in the language of the user's latest message. If it is Azerbaijani, "
    "reply in natural, correct Azerbaijani. You can talk about anything, and you are "
    "especially good at explaining cloud topics with simple examples. "
    "Keep answers short and clear unless the user asks for more detail."
)

supabase = create_client(SUPABASE_URL, SUPABASE_KEY) if SUPABASE_URL and SUPABASE_KEY else None

app = FastAPI(title="Cirro API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- Simple rate limiting (N requests per minute per IP) ----------
hits = defaultdict(deque)


def client_ip(request: Request) -> str:
    # Render sits behind a proxy, so request.client is the proxy's address.
    # The real visitor is the first address in X-Forwarded-For.
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    return forwarded or (request.client.host if request.client else "unknown")


def check_rate(ip: str):
    now = time.time()
    q = hits[ip]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        raise HTTPException(429, "Too many messages in a short time. Wait a minute and try again.")
    q.append(now)


# ---------- Request models ----------
class Turn(BaseModel):
    role: str  # "user" or "bot"
    text: str


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[Turn] = Field(default=[], max_length=40)
    session_id: str | None = Field(default=None, max_length=100)


# ---------- Gemini ----------
def ask_gemini(contents: list) -> tuple[str, str]:
    """Return (reply, model used). The reason for any failure is printed to Render Logs."""
    limited = False
    start = time.time()
    for model in MODELS:
        left = DEADLINE - (time.time() - start)
        if left < 5:
            break
        try:
            r = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={"x-goog-api-key": GEMINI_KEY},
                json={
                    "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                    "contents": contents,
                },
                timeout=min(30, left),
            )
            if not r.ok:
                limited = limited or r.status_code == 429
                print(f"Gemini error [{model}] {r.status_code}: {r.text[:300]}", flush=True)
                continue
            parts = r.json()["candidates"][0]["content"]["parts"]
            reply = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
            if reply:
                return reply, model
            print(f"Gemini returned an empty reply [{model}]", flush=True)
        except Exception as e:
            print(f"Gemini error [{model}]: {type(e).__name__}: {e}", flush=True)
    if limited:
        raise HTTPException(503, "The free Gemini limit is used up for now. Wait a minute and send it again.")
    raise HTTPException(502, "Gemini did not answer. Send your message again.")


def save_log(session_id, message, reply, model, ms) -> bool:
    """Save one question and answer. A database problem never blocks the reply."""
    if not supabase:
        return False
    row = {"session_id": session_id, "user_message": message, "bot_reply": reply}
    # The second attempt covers a table that does not have the two newer columns yet
    for data in ({**row, "model": model, "response_ms": ms}, row):
        try:
            supabase.table("chat_logs").insert(data).execute()
            return True
        except Exception as e:
            print("Log error:", e, flush=True)
    return False


# ---------- Endpoints ----------
@app.api_route("/", methods=["GET", "HEAD"])
def health():
    return {"status": "ok"}


db_check = {"at": 0.0, "ok": False}


@app.get("/health")
def health_details():
    """Used by the status lights on the website. The database is checked at most every 30 s."""
    if supabase and time.time() - db_check["at"] > 30:
        try:
            supabase.table("chat_logs").select("id").limit(1).execute()
            db_check["ok"] = True
        except Exception as e:
            print("Database check failed:", e, flush=True)
            db_check["ok"] = False
        db_check["at"] = time.time()
    return {"status": "ok", "database": bool(supabase) and db_check["ok"], "model": GEMINI_MODEL}


@app.post("/chat")
def chat(body: ChatIn, request: Request):
    check_rate(client_ip(request))

    contents = [
        {"role": "user" if t.role == "user" else "model", "parts": [{"text": t.text[:4000]}]}
        for t in body.history[-10:]
        if t.text
    ]
    contents.append({"role": "user", "parts": [{"text": body.message}]})

    start = time.time()
    reply, model = ask_gemini(contents)
    gemini_ms = int((time.time() - start) * 1000)

    start = time.time()
    saved = save_log(body.session_id, body.message, reply, model, gemini_ms)
    db_ms = int((time.time() - start) * 1000)

    return {"reply": reply, "model": model, "gemini_ms": gemini_ms, "db_ms": db_ms, "saved": saved}


def require_admin(token: str):
    if not ADMIN_TOKEN or not hmac.compare_digest(token.encode(), ADMIN_TOKEN.encode()):
        raise HTTPException(401, "Wrong admin token")
    if not supabase:
        raise HTTPException(503, "The database is not connected")


@app.get("/admin/logs")
def admin_logs(limit: int = Query(50, ge=1, le=200), x_admin_token: str = Header(default="")):
    require_admin(x_admin_token)
    res = (
        supabase.table("chat_logs")
        .select("*")
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )
    return res.data


@app.get("/admin/stats")
def admin_stats(x_admin_token: str = Header(default="")):
    require_admin(x_admin_token)

    def count(start=None, end=None):
        q = supabase.table("chat_logs").select("id", count="exact")
        if start:
            q = q.gte("created_at", start.isoformat())
        if end:
            q = q.lt("created_at", end.isoformat())
        return q.limit(1).execute().count or 0

    today = datetime.now(BAKU).replace(hour=0, minute=0, second=0, microsecond=0)
    daily = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        daily.append({"date": day.strftime("%Y-%m-%d"), "count": count(day, day + timedelta(days=1))})
    return {"total_requests": count(), "today": daily[-1]["count"], "daily": daily}
