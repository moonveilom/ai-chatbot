"""Part 3, AI: the connection to the Gemini API."""
import os
import time

import requests
from fastapi import HTTPException

GEMINI_KEY = os.environ["GEMINI_API_KEY"]
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
# If the main model is busy, over its limit or unavailable, the next one is tried
MODELS = list(dict.fromkeys([GEMINI_MODEL, "gemini-3.5-flash-lite", "gemini-3.8-flash"]))
DEADLINE = 60  # seconds one question may spend waiting for Gemini

SYSTEM_PROMPT = os.environ.get("SYSTEM_PROMPT") or (
    "You are CloudMate, a warm and friendly little cloud who helps students. "
    "You were built for a Cloud Technologies course. "
    "Always reply in the language of the user's latest message. If it is Azerbaijani, "
    "reply in natural, correct Azerbaijani. You can talk about anything, and you are "
    "especially good at explaining cloud topics with simple examples. "
    "Keep answers short and clear unless the user asks for more detail."
)


def build_contents(history, message: str) -> list:
    """Turn the last 10 messages and the new one into Gemini's format."""
    contents = [
        {"role": "user" if t.role == "user" else "model", "parts": [{"text": t.text[:4000]}]}
        for t in history[-10:]
        if t.text
    ]
    contents.append({"role": "user", "parts": [{"text": message}]})
    return contents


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
