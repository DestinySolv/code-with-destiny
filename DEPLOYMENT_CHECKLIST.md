# Code With Destiny — Production Launch Checklist

## 1. Deploy the App (Fastest: Render or Railway)
1. Unzip `code-with-destiny.zip` and push it to a private GitHub repository.
2. Connect the repo on **Render** (uses `render.yaml` + `Dockerfile` automatically with free HTTPS) or **Railway**.
3. Verify `GET /api/health` returns `{"status":"ok","app":"Code With Destiny"}`.

## 2. Create Your Owner Admin Account (Do Immediately After Deploy)
- Visit `https://your-domain.com/setup-admin` **once** and create your `super_admin` account.
- This route locks permanently (`403 Forbidden`) as soon as your account exists.
- Alternative: set `ADMIN_INIT_USERNAME`, `ADMIN_INIT_EMAIL`, and `ADMIN_INIT_PASSWORD` in your host's environment variables before the first boot.

## 3. Connect Persistent Storage & Database (Recommended Before Scaling)
- **PostgreSQL:** Provision a managed DB (Supabase / Neon / Render Postgres) and run `schema_postgres.sql`.
- **Private File Storage:** Store premium PDFs in a private **Cloudflare R2** or **AWS S3** bucket and generate short-lived signed download URLs after verifying `premium_access` on the server.

## 4. Optional Live AI Tutor Upgrade
Set these server-side environment variables (never expose API keys in frontend code):
- `AI_PROVIDER=openai_compatible`
- `AI_API_BASE_URL=https://api.openai.com/v1` (or your chosen compatible endpoint)
- `AI_API_KEY=<your-secret-key>`
- `AI_MODEL=gpt-4o-mini`

## 5. Upload Your Real Content
- Log in to `/admin` → **Upload & Resources** to replace demo PDFs with your own notes, cheat sheets, and study guides (`FREE` or `PREMIUM`).
- Update your real Instagram, TikTok, Facebook, and contact email under `/admin` → **Settings & Audit**.
