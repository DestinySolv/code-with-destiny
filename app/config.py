"""Application configuration loaded from environment variables."""
from pathlib import Path
import os
import secrets

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("CWD_DATA_DIR", str(BASE_DIR / "data")))
DB_PATH = Path(os.getenv("DATABASE_PATH", str(DATA_DIR / "code_with_destiny.db")))
STORAGE_DIR = Path(os.getenv("STORAGE_DIR", str(BASE_DIR / "storage")))
PUBLIC_UPLOADS_DIR = STORAGE_DIR / "public_uploads"
PRIVATE_UPLOADS_DIR = STORAGE_DIR / "private_uploads"
STATIC_DIR = BASE_DIR / "static"

for d in (DATA_DIR, PUBLIC_UPLOADS_DIR, PRIVATE_UPLOADS_DIR):
    d.mkdir(parents=True, exist_ok=True)

APP_NAME = os.getenv("APP_NAME", "Code With Destiny")
APP_ENV = os.getenv("APP_ENV", "development")
SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_urlsafe(48)
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
SESSION_COOKIE_NAME = "cwd_session"
SESSION_TTL_HOURS = int(os.getenv("SESSION_TTL_HOURS", "168"))  # 7 days

# Optional initial admin bootstrap from env (never hardcoded!)
ADMIN_INIT_USERNAME = os.getenv("ADMIN_INIT_USERNAME", "").strip()
ADMIN_INIT_EMAIL = os.getenv("ADMIN_INIT_EMAIL", "").strip()
ADMIN_INIT_PASSWORD = os.getenv("ADMIN_INIT_PASSWORD", "")

# Upload constraints
MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "25"))
MAX_UPLOAD_BYTES = MAX_UPLOAD_SIZE_MB * 1024 * 1024
ALLOWED_UPLOAD_EXTENSIONS = {
    ".pdf", ".txt", ".md", ".csv", ".json", ".py", ".js", ".ts",
    ".html", ".css", ".sql", ".png", ".jpg", ".jpeg", ".webp", ".zip"
}

# Optional external AI provider config (never exposed to frontend)
AI_PROVIDER = os.getenv("AI_PROVIDER", "local_rag")  # local_rag | openai_compatible
AI_API_BASE_URL = os.getenv("AI_API_BASE_URL", "").strip()
AI_API_KEY = os.getenv("AI_API_KEY", "").strip()
AI_MODEL = os.getenv("AI_MODEL", "gpt-4o-mini").strip()
AI_RATE_LIMIT_PER_MIN = int(os.getenv("AI_RATE_LIMIT_PER_MIN", "15"))

# Future payment modular flags (inactive until real provider configured)
PAYMENTS_ENABLED = os.getenv("PAYMENTS_ENABLED", "false").lower() == "true"
PAYMENT_PROVIDER = os.getenv("PAYMENT_PROVIDER", "").strip()
