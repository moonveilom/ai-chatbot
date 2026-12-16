"""Part 4, Database: saving and reading conversations in Supabase (PostgreSQL)."""
import os
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from supabase import create_client

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
BAKU = timezone(timedelta(hours=4))

supabase = create_client(SUPABASE_URL, SUPABASE_KEY) if SUPABASE_URL and SUPABASE_KEY else None


def table():
    if not supabase:
        raise HTTPException(503, "The database is not connected")
    return supabase.table("chat_logs")


def save_log(session_id, message, reply, model, ms) -> bool:
    """Save one question and answer. A database problem never blocks the reply."""
    if not supabase:
        return False
    row = {"session_id": session_id, "user_message": message, "bot_reply": reply}
    # The second attempt covers a table that does not have the two newer columns yet
    for data in ({**row, "model": model, "response_ms": ms}, row):
        try:
            table().insert(data).execute()
            return True
        except Exception as e:
            print("Log error:", e, flush=True)
    return False


def latest_logs(limit: int) -> list:
    return table().select("*").order("created_at", desc=True).limit(limit).execute().data


def count_logs(start=None, end=None) -> int:
    query = table().select("id", count="exact")
    if start:
        query = query.gte("created_at", start.isoformat())
    if end:
        query = query.lt("created_at", end.isoformat())
    return query.limit(1).execute().count or 0


def usage_stats() -> dict:
    """Total questions plus one count for each of the last 7 days, in Baku time."""
    today = datetime.now(BAKU).replace(hour=0, minute=0, second=0, microsecond=0)
    daily = []
    for days_ago in range(6, -1, -1):
        day = today - timedelta(days=days_ago)
        daily.append({"date": day.strftime("%Y-%m-%d"), "count": count_logs(day, day + timedelta(days=1))})
    return {"total_requests": count_logs(), "today": daily[-1]["count"], "daily": daily}
