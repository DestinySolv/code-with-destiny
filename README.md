# Code With Destiny — Learn. Build. Create.

> **Learn Code, AI & Cybersecurity. Build Your Future.**

A complete, working, scalable educational platform built with **FastAPI**, a **relational SQLite database** (with a matching `schema_postgres.sql` for PostgreSQL production migration), **scrypt password hashing**, **DB-backed HttpOnly sessions + CSRF protection + RBAC**, **protected offline PDF downloads**, **PWA support**, and a responsive **Dark/Light SPA frontend**.

## Quick Start (Local)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Open `http://127.0.0.1:8000`.

## Initial Administrator Setup (No Hardcoded Passwords)

Choose **one** method:
1. **Protected One-Time Web Setup**: Start the app and visit `http://127.0.0.1:8000/setup-admin`. This endpoint automatically locks permanently once the first `super_admin` is created.
2. **Environment Variables**: Set `ADMIN_INIT_USERNAME`, `ADMIN_INIT_EMAIL`, and `ADMIN_INIT_PASSWORD` in `.env` before starting the server.

## Key Security Architecture
- Passwords hashed with `hashlib.scrypt` + unique 16-byte salt (constant-time `hmac.compare_digest`).
- Sessions stored hashed (`SHA-256`) in SQLite/PostgreSQL and sent via `HttpOnly`, `SameSite=Lax` cookies (`Secure` enabled via `COOKIE_SECURE=true`).
- CSRF tokens required via `X-CSRF-Token` on authenticated mutations.
- Protected premium files live in `storage/private_uploads/` — **never** mounted as public static URLs. Downloads stream through `/api/resources/{id}/download` with server-side authorization and `Cache-Control: no-store, private`.
- Service Worker (`sw.js`) caches only the public app shell and explicitly skips `/api/*` so premium downloads are never cached insecurely.
- Coding Playground runs HTML/CSS/JS inside a sandboxed `<iframe sandbox="allow-scripts allow-modals">`.
- Cybersecurity Laboratory uses strictly simulated, authorized defensive datasets.

## Running Automated Tests

```bash
python3 tests/test_app.py
```

## Production External Services (Optional)
- **PostgreSQL**: Apply `schema_postgres.sql` on Supabase, Neon, RDS, or Railway.
- **Object Storage (S3 / Cloudflare R2)**: Store private premium files in a private bucket and serve via short-lived signed URLs after verifying `premium_access`.
- **AI Provider**: Set `AI_PROVIDER=openai_compatible`, `AI_API_BASE_URL`, `AI_API_KEY`, and `AI_MODEL` in `.env` to upgrade Code With Destiny AI from built-in Local RAG to a live LLM while keeping keys strictly server-side.
- **Payments (Future Phase 6)**: Modular `PAYMENTS_ENABLED=false` flag ready for Stripe/Paystack/Flutterwave webhooks.
