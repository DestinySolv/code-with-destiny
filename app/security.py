"""Security helpers: scrypt password hashing, DB-backed sessions, CSRF, RBAC, rate limiting."""
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import re
import secrets
import time
from typing import Optional

from fastapi import HTTPException, Request, Response

from app.config import COOKIE_SECURE, SESSION_COOKIE_NAME, SESSION_TTL_HOURS
from app.db import get_db

# Role hierarchy
ROLE_LEVEL = {
    "student": 1,
    "moderator": 2,
    "content_admin": 3,
    "super_admin": 4,
}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_iso(dt: Optional[datetime] = None) -> str:
    return (dt or utc_now()).strftime("%Y-%m-%dT%H:%M:%SZ")


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, salt_hex, dk_hex = stored_hash.split("$", 2)
        if scheme != "scrypt":
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(dk_hex)
        actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def validate_password_strength(password: str) -> Optional[str]:
    if len(password) < 8:
        return "Password must be at least 8 characters long."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "Password must include at least one letter and one number."
    return None


def validate_username(username: str) -> Optional[str]:
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,32}", username):
        return "Username must be 3-32 characters (letters, numbers, _, ., -)."
    return None


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(response: Response, user_id: int, request: Request) -> str:
    raw_token = secrets.token_urlsafe(32)
    token_hash = hash_token(raw_token)
    csrf_token = secrets.token_urlsafe(24)
    expires_at = utc_iso(utc_now() + timedelta(hours=SESSION_TTL_HOURS))
    ip = request.client.host if request.client else "unknown"
    ua = (request.headers.get("user-agent") or "")[:240]

    with get_db() as conn:
        conn.execute(
            """INSERT INTO sessions (user_id, token_hash, csrf_token, ip_address, user_agent, created_at, expires_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, token_hash, csrf_token, ip, ua, utc_iso(), expires_at),
        )
        conn.execute("UPDATE users SET last_active_at = ? WHERE id = ?", (utc_iso(), user_id))

    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=raw_token,
        max_age=SESSION_TTL_HOURS * 3600,
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
        path="/",
    )
    return csrf_token


def destroy_session(request: Request, response: Response) -> None:
    raw_token = request.cookies.get(SESSION_COOKIE_NAME)
    if raw_token:
        with get_db() as conn:
            conn.execute("DELETE FROM sessions WHERE token_hash = ?", (hash_token(raw_token),))
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")


def get_current_user_optional(request: Request) -> Optional[dict]:
    raw_token = request.cookies.get(SESSION_COOKIE_NAME)
    if not raw_token:
        return None
    token_hash = hash_token(raw_token)
    with get_db() as conn:
        row = conn.execute(
            """SELECT u.id, u.username, u.email, u.full_name, u.bio, u.role, u.is_active,
                      u.is_profile_public, u.created_at, u.last_active_at,
                      s.id AS session_id, s.csrf_token, s.expires_at,
                      p.status AS premium_status, p.expires_at AS premium_expires_at
               FROM sessions s
               JOIN users u ON u.id = s.user_id
               LEFT JOIN premium_access p ON p.user_id = u.id AND p.status = 'active'
               WHERE s.token_hash = ?""",
            (token_hash,),
        ).fetchone()
        if not row:
            return None
        if not row["is_active"]:
            return None
        if row["expires_at"] < utc_iso():
            conn.execute("DELETE FROM sessions WHERE id = ?", (row["session_id"],))
            return None

        premium_active = False
        prem_exp = row["premium_expires_at"]
        if row["premium_status"] == "active":
            if not prem_exp or prem_exp > utc_iso():
                premium_active = True
            else:
                conn.execute(
                    "UPDATE premium_access SET status = 'expired' WHERE user_id = ? AND status = 'active'",
                    (row["id"],),
                )

        return {
            "id": row["id"],
            "username": row["username"],
            "email": row["email"],
            "full_name": row["full_name"] or row["username"],
            "bio": row["bio"] or "",
            "role": row["role"],
            "is_active": bool(row["is_active"]),
            "is_profile_public": bool(row["is_profile_public"]),
            "created_at": row["created_at"],
            "last_active_at": row["last_active_at"],
            "csrf_token": row["csrf_token"],
            "is_premium": premium_active or row["role"] in ("super_admin", "content_admin"),
            "premium_status": "ACTIVE" if premium_active else "FREE",
            "premium_expires_at": prem_exp if premium_active else None,
        }


def require_user(request: Request) -> dict:
    user = get_current_user_optional(request)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return user


def require_csrf(request: Request, user: dict) -> None:
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    header_token = request.headers.get("X-CSRF-Token", "")
    if not header_token or not hmac.compare_digest(header_token, user.get("csrf_token", "")):
        raise HTTPException(status_code=403, detail="Invalid or missing CSRF token.")


def require_role(request: Request, min_role: str = "content_admin") -> dict:
    user = require_user(request)
    if ROLE_LEVEL.get(user["role"], 0) < ROLE_LEVEL.get(min_role, 99):
        raise HTTPException(status_code=403, detail="Administrator access required.")
    return user


def has_resource_access(user: Optional[dict], access_level: str) -> bool:
    if access_level.upper() == "FREE":
        return True
    if not user:
        return False
    return bool(user.get("is_premium"))


# Simple in-memory sliding window rate limiter
_RATE_BUCKETS: dict[str, deque] = defaultdict(deque)


def check_rate_limit(key: str, max_requests: int, window_seconds: int = 60) -> None:
    now = time.monotonic()
    q = _RATE_BUCKETS[key]
    cutoff = now - window_seconds
    while q and q[0] < cutoff:
        q.popleft()
    if len(q) >= max_requests:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded. Please wait before trying again.",
        )
    q.append(now)


def sanitize_filename(filename: str) -> str:
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", filename.strip())
    return name[:120] or "resource"


def log_admin_action(admin_id: int, action: str, target_type: str = "", target_id: str = "", details: str = "") -> None:
    with get_db() as conn:
        conn.execute(
            """INSERT INTO admin_actions (admin_id, action, target_type, target_id, details, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (admin_id, action, target_type, str(target_id), details[:1000], utc_iso()),
        )


def validate_email(email: str) -> Optional[str]:
    cleaned = email.strip()
    if len(cleaned) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", cleaned):
        return "Please enter a valid email address."
    return None
