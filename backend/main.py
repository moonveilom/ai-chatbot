import os
import time
from collections import defaultdict, deque

import requests
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from supabase import create_client

# ---------- Konfiqurasiya (environment variables) ----------
GEMINI_KEY = os.environ["GEMINI_API_KEY"]
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")  # cari adı AI Studio-dan yoxlayın
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")
ALLOWED_ORIGINS = os.environ.get("ALLOWED_ORIGINS", "*").split(",")
RATE_LIMIT = int(os.environ.get("RATE_LIMIT_PER_MIN", "15"))

SYSTEM_PROMPT = (
    "Sən faydalı, mehriban AI köməkçisən. İstifadəçi hansı dildə yazırsa, "
    "o dildə (əsasən Azərbaycan dilində) qısa və aydın cavab ver."
)

supabase = create_client(SUPABASE_URL, SUPABASE_KEY) if SUPABASE_URL and SUPABASE_KEY else None

app = FastAPI(title="Cloud AI Chatbot")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- Sadə rate limiting (IP başına dəqiqədə N sorğu) ----------
hits = defaultdict(deque)


def check_rate(ip: str):
    now = time.time()
    q = hits[ip]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        raise HTTPException(429, "Çox sorğu göndərdiniz. Bir az gözləyin.")
    q.append(now)


# ---------- Modellər ----------
class Turn(BaseModel):
    role: str  # "user" və ya "bot"
    text: str = Field(max_length=4000)


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[Turn] = []
    session_id: str | None = None


# ---------- Endpointlər ----------
@app.get("/")
def health():
    return {"status": "ok"}


@app.post("/chat")
def chat(body: ChatIn, request: Request):
    ip = request.client.host if request.client else "unknown"
    check_rate(ip)

    contents = [
        {"role": "user" if t.role == "user" else "model", "parts": [{"text": t.text}]}
        for t in body.history[-10:]
    ]
    contents.append({"role": "user", "parts": [{"text": body.message}]})

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent"
    )
    try:
        r = requests.post(
            url,
            headers={"x-goog-api-key": GEMINI_KEY},
            json={
                "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                "contents": contents,
            },
            timeout=40,
        )
        r.raise_for_status()
        reply = r.json()["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        raise HTTPException(502, "AI xidmətindən cavab alına bilmədi. Bir az sonra yenidən cəhd edin.")

    # Sorğunun qeydə alınması (xəta olsa belə cavab istifadəçiyə çatır)
    if supabase:
        try:
            supabase.table("chat_logs").insert(
                {
                    "session_id": body.session_id,
                    "user_message": body.message,
                    "bot_reply": reply,
                }
            ).execute()
        except Exception as e:
            print("Log xətası:", e)

    return {"reply": reply}


def require_admin(token: str):
    if not ADMIN_TOKEN or token != ADMIN_TOKEN:
        raise HTTPException(401, "İcazə yoxdur")
    if not supabase:
        raise HTTPException(503, "Verilənlər bazası qoşulmayıb")


@app.get("/admin/logs")
def admin_logs(limit: int = 50, x_admin_token: str = Header(default="")):
    require_admin(x_admin_token)
    res = (
        supabase.table("chat_logs")
        .select("*")
        .order("created_at", desc=True)
        .limit(min(limit, 200))
        .execute()
    )
    return res.data


@app.get("/admin/stats")
def admin_stats(x_admin_token: str = Header(default="")):
    require_admin(x_admin_token)
    res = supabase.table("chat_logs").select("id", count="exact").limit(1).execute()
    return {"total_requests": res.count}
