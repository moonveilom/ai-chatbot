# CloudMate

A cloud-based AI chatbot that shows the trip every message takes through the cloud.
Built for the Cloud Technologies course.

Website: https://moonveilom.github.io/ai-chatbot/

```
Browser (GitHub Pages) -> Render (FastAPI) -> Gemini API
                                |
                                +-> Supabase (PostgreSQL)
```

## Project parts

| Part | Files | Cloud topic |
|---|---|---|
| 1. Frontend and design | `docs/index.html`, `docs/style.css`, `docs/js/app.js`, `docs/js/trip.js` | Static hosting |
| 2. Backend API | `backend/main.py`, `backend/requirements.txt`, `docs/js/chat.js` | PaaS, REST API |
| 3. AI integration | `backend/ai.py`, `docs/js/markdown.js`, `tests/test_ai.py` | AI as a service, fault tolerance |
| 4. Database and dashboard | `backend/database.py`, `supabase.sql`, `docs/js/dashboard.js` | Managed database |
| 5. Security | `backend/security.py`, `tests/test_security.py` | Secrets, CORS, rate limiting |
| 6. DevOps and monitoring | `.github/workflows/tests.yml`, `backend/monitoring.py`, `docs/js/status.js`, `tests/test_api.py`, `tests/conftest.py` | CI/CD, monitoring |

## Environment variables (Render)

| Name | Value |
|---|---|
| `GEMINI_API_KEY` | Key from Google AI Studio |
| `GEMINI_MODEL` | For example `gemini-3.8-flash` |
| `SUPABASE_URL`, `SUPABASE_KEY` | Project URL and `service_role` key |
| `ADMIN_TOKEN` | Long random text for the dashboard |
| `ALLOWED_ORIGINS` | `https://moonveilom.github.io` |
| `RATE_LIMIT_PER_MIN` | Optional, 60 by default |

## Run the tests

```
pip install -r backend/requirements.txt pytest httpx
pytest tests
```
