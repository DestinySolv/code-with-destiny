"""Homepage real stats, settings, blog, newsletter, global search, recommendations, announcements, and analytics ping."""
import hashlib
import json
import secrets
from typing import Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.db import get_db
from app.security import check_rate_limit, get_current_user_optional, utc_iso, validate_email

router = APIRouter(prefix="/api", tags=["growth"])


@router.get("/site-config")
def get_site_config():
    with get_db() as conn:
        rows = conn.execute("SELECT key, value FROM site_settings").fetchall()
        settings = {r["key"]: r["value"] for r in rows}
        anns = [
            dict(r)
            for r in conn.execute(
                "SELECT id, title, message, pillar, created_at FROM announcements WHERE is_active = 1 ORDER BY created_at DESC LIMIT 5"
            ).fetchall()
        ]
    return {"settings": settings, "announcements": anns}


@router.get("/stats")
def get_real_platform_stats():
    """Return ONLY real database counts — never fabricated statistics."""
    with get_db() as conn:
        return {
            "total_courses": conn.execute("SELECT COUNT(*) FROM courses WHERE is_published = 1").fetchone()[0],
            "total_lessons": conn.execute("SELECT COUNT(*) FROM lessons").fetchone()[0],
            "total_resources": conn.execute("SELECT COUNT(*) FROM resources WHERE is_published = 1").fetchone()[0],
            "total_challenges": conn.execute("SELECT COUNT(*) FROM challenges WHERE is_published = 1").fetchone()[0],
            "total_cyber_labs": conn.execute("SELECT COUNT(*) FROM cyber_labs WHERE is_published = 1").fetchone()[0],
            "total_projects": conn.execute("SELECT COUNT(*) FROM projects WHERE is_published = 1").fetchone()[0],
            "registered_users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
            "total_downloads": conn.execute("SELECT COALESCE(SUM(download_count), 0) FROM resources").fetchone()[0],
        }


@router.get("/blog")
def list_blog_posts(pillar: Optional[str] = None):
    sql = "SELECT * FROM blog_posts WHERE is_published = 1"
    params = []
    if pillar:
        sql += " AND pillar = ?"
        params.append(pillar)
    sql += " ORDER BY published_at DESC"
    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["tags"] = json.loads(d.pop("tags_json") or "[]")
            out.append(d)
    return out


@router.get("/blog/{slug}")
def get_blog_post(slug: str):
    with get_db() as conn:
        r = conn.execute("SELECT * FROM blog_posts WHERE slug = ? AND is_published = 1", (slug,)).fetchone()
        if not r:
            raise HTTPException(status_code=404, detail="Article not found.")
        d = dict(r)
        d["tags"] = json.loads(d.pop("tags_json") or "[]")
    return d


class NewsletterBody(BaseModel):
    email: str


@router.post("/newsletter/subscribe")
def subscribe_newsletter(body: NewsletterBody, request: Request):
    if err := validate_email(body.email):
        raise HTTPException(status_code=400, detail=err)
    ip = request.client.host if request.client else "unknown"
    check_rate_limit(f"newsletter:{ip}", max_requests=10, window_seconds=60)
    token = secrets.token_urlsafe(24)
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id, is_active, unsubscribe_token FROM newsletter_subscribers WHERE email = ?", (body.email,)
        ).fetchone()
        if existing:
            conn.execute("UPDATE newsletter_subscribers SET is_active = 1 WHERE id = ?", (existing["id"],))
            return {"message": "You are subscribed to Code With Destiny updates.", "unsubscribe_token": existing["unsubscribe_token"]}
        conn.execute(
            "INSERT INTO newsletter_subscribers (email, is_active, unsubscribe_token, subscribed_at) VALUES (?, 1, ?, ?)",
            (body.email, token, utc_iso()),
        )
    return {"message": "Subscribed successfully!", "unsubscribe_token": token}


@router.get("/newsletter/unsubscribe/{token}")
def unsubscribe_newsletter(token: str):
    with get_db() as conn:
        row = conn.execute("SELECT id FROM newsletter_subscribers WHERE unsubscribe_token = ?", (token,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Invalid unsubscribe token.")
        conn.execute("UPDATE newsletter_subscribers SET is_active = 0 WHERE id = ?", (row["id"],))
    return {"message": "You have been unsubscribed from Code With Destiny updates."}


@router.get("/search")
def global_search(
    q: str = "",
    pillar: Optional[str] = None,
    difficulty: Optional[str] = None,
    access: Optional[str] = None,
    item_type: Optional[str] = None,
):
    term = q.strip()
    like = f"%{term}%"
    results = {"courses": [], "resources": [], "projects": [], "blog": []}
    with get_db() as conn:
        if not item_type or item_type == "course":
            sql = "SELECT id, title, slug, pillar, difficulty, access_level, description FROM courses WHERE is_published = 1 AND (title LIKE ? OR description LIKE ?)"
            params = [like, like]
            if pillar:
                sql += " AND pillar = ?"; params.append(pillar)
            if difficulty:
                sql += " AND difficulty = ?"; params.append(difficulty)
            if access:
                sql += " AND access_level = ?"; params.append(access.upper())
            results["courses"] = [dict(r) for r in conn.execute(sql + " LIMIT 20", params).fetchall()]

        if not item_type or item_type == "resource":
            sql = "SELECT id, title, slug, pillar, resource_type, difficulty, access_level, file_format, description FROM resources WHERE is_published = 1 AND (title LIKE ? OR description LIKE ? OR tags_json LIKE ?)"
            params = [like, like, like]
            if pillar:
                sql += " AND pillar = ?"; params.append(pillar)
            if difficulty:
                sql += " AND difficulty = ?"; params.append(difficulty)
            if access:
                sql += " AND access_level = ?"; params.append(access.upper())
            results["resources"] = [dict(r) for r in conn.execute(sql + " LIMIT 20", params).fetchall()]

        if not item_type or item_type == "project":
            sql = "SELECT id, title, slug, pillar, difficulty, description FROM projects WHERE is_published = 1 AND (title LIKE ? OR description LIKE ?)"
            params = [like, like]
            if pillar:
                sql += " AND pillar = ?"; params.append(pillar)
            if difficulty:
                sql += " AND difficulty = ?"; params.append(difficulty)
            results["projects"] = [dict(r) for r in conn.execute(sql + " LIMIT 20", params).fetchall()]

        if not item_type or item_type == "blog":
            sql = "SELECT id, title, slug, pillar, summary FROM blog_posts WHERE is_published = 1 AND (title LIKE ? OR summary LIKE ? OR content_markdown LIKE ?)"
            params = [like, like, like]
            if pillar:
                sql += " AND pillar = ?"; params.append(pillar)
            results["blog"] = [dict(r) for r in conn.execute(sql + " LIMIT 20", params).fetchall()]
    return results


@router.get("/recommendations")
def get_recommendations(request: Request):
    user = get_current_user_optional(request)
    with get_db() as conn:
        fav_pillar = None
        if user:
            row = conn.execute(
                """SELECT c.pillar, COUNT(*) AS cnt FROM enrollments e
                   JOIN courses c ON c.id = e.course_id
                   WHERE e.user_id = ? GROUP BY c.pillar ORDER BY cnt DESC LIMIT 1""",
                (user["id"],),
            ).fetchone()
            if row:
                fav_pillar = row["pillar"]
        if fav_pillar:
            courses = [
                dict(r) for r in conn.execute(
                    "SELECT id, title, slug, pillar, difficulty, access_level, duration FROM courses WHERE is_published = 1 AND pillar = ? LIMIT 3",
                    (fav_pillar,),
                ).fetchall()
            ]
            resources = [
                dict(r) for r in conn.execute(
                    "SELECT id, title, slug, pillar, resource_type, access_level, file_format FROM resources WHERE is_published = 1 AND pillar = ? LIMIT 3",
                    (fav_pillar,),
                ).fetchall()
            ]
        else:
            courses = [
                dict(r) for r in conn.execute(
                    "SELECT id, title, slug, pillar, difficulty, access_level, duration FROM courses WHERE is_published = 1 ORDER BY is_featured DESC LIMIT 3"
                ).fetchall()
            ]
            resources = [
                dict(r) for r in conn.execute(
                    "SELECT id, title, slug, pillar, resource_type, access_level, file_format FROM resources WHERE is_published = 1 AND access_level = 'FREE' ORDER BY is_featured DESC LIMIT 3"
                ).fetchall()
            ]
    return {"focus_pillar": fav_pillar or "all", "courses": courses, "resources": resources}


class AnalyticsPingBody(BaseModel):
    path: str = "/"
    event_type: str = "pageview"


@router.post("/analytics/ping")
def analytics_ping(body: AnalyticsPingBody, request: Request):
    user = get_current_user_optional(request)
    ip = request.client.host if request.client else "unknown"
    ua = request.headers.get("user-agent") or ""
    visitor_hash = hashlib.sha256(f"{ip}|{ua[:80]}".encode("utf-8")).hexdigest()[:16]
    with get_db() as conn:
        conn.execute(
            """INSERT INTO analytics_events (event_type, path, visitor_hash, user_id, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (body.event_type[:32], body.path[:200], visitor_hash, user["id"] if user else None, utc_iso()),
        )
    return {"ok": True}
