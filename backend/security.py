"""Part 5, Security: secrets, allowed websites, rate limiting and admin access."""
import hmac
import os
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")
RATE_LIMIT = int(os.environ.get("RATE_LIMIT_PER_MIN", "60"))

# Websites whose pages may call this API from a browser (CORS).
# A trailing "/" would break the match, so it is removed.
ALLOWED_ORIGINS = [
    o.strip().rstrip("/") for o in os.environ.get("ALLOWED_ORIGINS", "*").split(",") if o.strip()
]

hits = defaultdict(deque)  # visitor address -> times of recent messages


def client_ip(request: Request) -> str:
    # Render sits behind a proxy, so request.client is the proxy's address.
    # The real visitor is the first address in X-Forwarded-For.
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    return forwarded or (request.client.host if request.client else "unknown")


def check_rate(request: Request):
    """Allow at most RATE_LIMIT messages per minute from one address."""
    now = time.time()
    recent = hits[client_ip(request)]
    while recent and now - recent[0] > 60:
        recent.popleft()
    if len(recent) >= RATE_LIMIT:
        raise HTTPException(429, "Too many messages in a short time. Wait a minute and try again.")
    recent.append(now)


def require_admin(token: str):
    """compare_digest takes the same time for any wrong token, so timing reveals nothing."""
    if not ADMIN_TOKEN or not hmac.compare_digest(token.encode(), ADMIN_TOKEN.encode()):
        raise HTTPException(401, "Wrong admin token")
