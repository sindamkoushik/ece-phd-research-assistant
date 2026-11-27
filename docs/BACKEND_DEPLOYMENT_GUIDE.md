# Backend Deployment & Operations Guide

## 1. Architecture Components
- **API Server:** Python 3.11 + FastAPI + Uvicorn (2+ workers)
- **Primary Database:** PostgreSQL 16 (`backend/schema.sql` defines all 20 entities with indexes and constraints)
- **Cache / Rate-Limiting:** Redis 7
- **Push Notifications:** Firebase Admin SDK (server-side service account JSON)

## 2. Deployment with Docker Compose
```bash
cd backend
cp .env.example .env
# Edit .env: set strong POSTGRES_PASSWORD, ADMIN_API_KEY, JWT_SECRET_KEY, and optional AI/API keys
docker compose up -d --build
```
Verify health:
```bash
curl -s http://localhost:8000/api/v1/sync/status
```

## 3. HTTPS & Reverse Proxy (Mandatory for Android Production)
The Android app enforces HTTPS (`usesCleartextTraffic="false"`). Place **Caddy** or **Nginx + Let's Encrypt** in front of port `8000`:
```caddyfile
api.yourdomain.org {
    reverse_proxy localhost:8000
}
```

## 4. Configuring AI Providers & Credentials
All API keys reside strictly on the server (never inside the Android APK):
- Set `AI_PROVIDER=gemini` with `GEMINI_API_KEY=...` (or `openai` / `anthropic`).
- Set `OPENALEX_CONTACT_EMAIL` and `CROSSREF_CONTACT_EMAIL` for polite-pool academic API access.
- Optional paid/registered keys: `IEEE_XPLORE_API_KEY`, `SEMANTIC_SCHOLAR_API_KEY`, `NCBI_PUBMED_API_KEY`.
- Mount your Firebase service account JSON at the path specified by `FIREBASE_CREDENTIALS_PATH`.

## 5. Admin & Source Management Panel
Access `GET /api/v1/admin/panel` or `/docs` with header `X-Admin-Key: <ADMIN_API_KEY>`.
You can add, edit, disable, or manually sync RSS/API sources and inspect `source_sync_logs` without rebuilding the Android APK.

## 6. Database Backups
Schedule nightly PostgreSQL dumps:
```bash
docker exec -t ece-postgres pg_dump -U ece_user ece_phd_db | gzip > backup_$(date +%F).sql.gz
```
