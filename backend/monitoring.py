"""Part 6, Monitoring: tells the website whether each service is working."""
import time

import database
from ai import GEMINI_MODEL

last_check = {"at": 0.0, "ok": False}


def health_report() -> dict:
    """The database is asked at most once every 30 seconds, so checks stay cheap."""
    if database.supabase and time.time() - last_check["at"] > 30:
        try:
            database.latest_logs(1)
            last_check["ok"] = True
        except Exception as e:
            print("Database check failed:", e, flush=True)
            last_check["ok"] = False
        last_check["at"] = time.time()
    return {
        "status": "ok",
        "database": bool(database.supabase) and last_check["ok"],
        "model": GEMINI_MODEL,
    }
