# Cloud-Based AI Chatbot

Web interfeys (HTML/JS) → FastAPI backend (Render) → Gemini API, sorğular Supabase-də qeydə alınır.

## Qovluq strukturu
```
backend/   main.py, requirements.txt, .env.example
frontend/  index.html
supabase.sql
```

## Qurulum addımları

### 1. Gemini API açarı
https://aistudio.google.com → "Get API key" → açarı kopyalayın.

### 2. Supabase (qeydlər üçün)
1. https://supabase.com → yeni layihə yaradın.
2. SQL Editor-də `supabase.sql` faylının məzmununu işə salın.
3. Project Settings → API bölməsindən `Project URL` və `service_role` açarını götürün (açarı heç kimlə paylaşmayın).

### 3. GitHub
Layihəni GitHub repozitoriyasına yükləyin. `.env` faylını yükləməyin.

### 4. Backend-i Render-də deploy edin
1. https://render.com → New → Web Service → GitHub repo seçin.
2. Root Directory: `backend`
3. Build Command: `pip install -r requirements.txt`
4. Start Command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Plan: Free
6. Environment bölməsinə `.env.example`-dakı dəyişənləri öz dəyərlərinizlə əlavə edin.
7. Deploy bitəndə `https://xxxx.onrender.com` ünvanını götürün.

### 5. Frontend-i GitHub Pages-də yerləşdirin
1. `frontend/index.html` içində `API_URL` dəyərini Render ünvanınızla əvəz edin.
2. Repo → Settings → Pages → branch seçin, qovluq olaraq `/frontend` (və ya faylı kökə köçürün).
3. Render-də `ALLOWED_ORIGINS` dəyərini `https://istifadeci_adi.github.io` edin.

### 6. Test
- Saytı açıb sual verin.
- Supabase → Table Editor → `chat_logs` cədvəlində qeydləri yoxlayın.
- Admin: `GET /admin/logs` və `GET /admin/stats` (header: `X-Admin-Token: sizin_token`).

## Lokal işə salmaq
```
cd backend
pip install -r requirements.txt
export GEMINI_API_KEY=... SUPABASE_URL=... SUPABASE_KEY=...
uvicorn main:app --reload
```
Sonra `frontend/index.html`-də `API_URL = "http://127.0.0.1:8000"` yazıb faylı brauzerdə açın.

## Qeyd
- Render-in pulsuz planı istifadə olunmayanda yuxuya gedir, ilk sorğu 30-60 saniyə çəkə bilər.
- Pulsuz limitlər və model adları dəyişə bilər, rəsmi saytlardan yoxlayın.
