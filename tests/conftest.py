"""Shared test setup. Gemini is replaced with a fake, so tests need no real keys."""
import os
import sys
from pathlib import Path

import pytest

os.environ["GEMINI_API_KEY"] = "test-key"
os.environ["GEMINI_MODEL"] = "main-model"
os.environ["ADMIN_TOKEN"] = "test-token"
os.environ["RATE_LIMIT_PER_MIN"] = "3"
os.environ.pop("SUPABASE_URL", None)
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from fastapi.testclient import TestClient  # noqa: E402

import ai  # noqa: E402
import main  # noqa: E402
import security  # noqa: E402


class FakeReply:
    def __init__(self, status, text=""):
        self.status_code, self.ok, self.text = status, status == 200, text

    def json(self):
        return {"candidates": [{"content": {"parts": [{"text": self.text}]}}]}


@pytest.fixture
def gemini(monkeypatch):
    """Set gemini["busy"] to the models that should fail with "limit reached"."""
    state = {"busy": []}

    def post(url, **kwargs):
        busy = any(model in url for model in state["busy"])
        return FakeReply(429, "limit") if busy else FakeReply(200, "Salam!")

    monkeypatch.setattr(ai.requests, "post", post)
    return state


@pytest.fixture
def client(gemini):
    security.hits.clear()
    return TestClient(main.app)
