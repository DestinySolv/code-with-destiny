"""Administrator dashboard, CMS, real file upload, user & premium management, settings, and audit log."""
from datetime import timedelta
import json
import re
from typing import Optional
import uuid

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel

from app.config import (
    ALLOWED_UPLOAD_EXTENSIONS,
    MAX_UPLOAD_BYTES,
    PRIVATE_UPLOADS_DIR,
    PUBLIC_UPLOADS_DIR,
)
from app.db import get_db
from app.security import (
    log_admin_action,
    require_csrf,
    require_role,
    sanitize_filename,
    utc_iso,
    utc_now,
)

router = APIRouter(prefix="/api/admin", tags=["admin"])


def _cutoff_for_range(period: str) -> Optional[str]:
    now = utc_now()
    if period == "today":
        return now.replace(hour=0, minute=0, second=0, microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")
    if period == "7d":
        return utc_iso(now - timedelta(days=7))
    if period == "30d":
        return utc_iso(now - timedelta(days=30))
    if period == "90d":
        return utc_iso(now - timedelta(days=90))
    return None


def _slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or f"item-{uuid.uuid4().hex[:6]}"


@router.get("/overview")
def admin_overview(request: Request, period: str = "30d"):
    require_role(request, "moderator")
    cutoff = _cutoff_for_range(period)

    with get_db() as conn:
        if cutoff:
            total_visitors = conn.execute(
                "SELECT COUNT(*) FROM analytics_events WHERE event_type = 'pageview' AND created_at >= ?", (cutoff,)
            ).fetchone()[0]
            unique_visitors = conn.execute(
                "SELECT COUNT(DISTINCT visitor_hash) FROM analytics_events WHERE event_type = 'pageview' AND created_at >= ?", (cutoff,)
            ).fetchone()[0]
            downloads_in_period = conn.execute(
                "SELECT COUNT(*) FROM downloads WHERE downloaded_at >= ?", (cutoff,)
            ).fetchone()[0]
            active_users = conn.execute(
                "SELECT COUNT(*) FROM users WHERE last_active_at >= ?", (cutoff,)
            ).fetchone()[0]
            daily_views = [
                dict(r) for r in conn.execute(
                    """SELECT substr(created_at, 1, 10) AS day, COUNT(*) AS views
                       FROM analytics_events WHERE event_type = 'pageview' AND created_at >= ?
                       GROUP BY day ORDER BY day""",
                    (cutoff,),
                ).fetchall()
            ]
        else:
            total_visitors = conn.execute("SELECT COUNT(*) FROM analytics_events WHERE event_type = 'pageview'").fetchone()[0]
            unique_visitors = conn.execute("SELECT COUNT(DISTINCT visitor_hash) FROM analytics_events WHERE event_type = 'pageview'").fetchone()[0]
            downloads_in_period = conn.execute("SELECT COUNT(*) FROM downloads").fetchone()[0]
            active_users = conn.execute("SELECT COUNT(*) FROM users WHERE is_active = 1").fetchone()[0]
            daily_views = [
                dict(r) for r in conn.execute(
                    """SELECT substr(created_at, 1, 10) AS day, COUNT(*) AS views
                       FROM analytics_events WHERE event_type = 'pageview'
                       GROUP BY day ORDER BY day LIMIT 90"""
                ).fetchall()
            ]

        metrics = {
            "total_visitors": total_visitors,
            "unique_visitors": unique_visitors,
            "registered_users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
            "active_users": active_users,
            "total_downloads": conn.execute("SELECT COALESCE(SUM(download_count), 0) FROM resources").fetchone()[0],
            "period_downloads": downloads_in_period,
            "total_courses": conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0],
            "total_resources": conn.execute("SELECT COUNT(*) FROM resources").fetchone()[0],
            "premium_users": conn.execute("SELECT COUNT(DISTINCT user_id) FROM premium_access WHERE status = 'active'").fetchone()[0],
            "newsletter_subscribers": conn.execute("SELECT COUNT(*) FROM newsletter_subscribers WHERE is_active = 1").fetchone()[0],
        }

        popular_resources = [
            dict(r) for r in conn.execute(
                "SELECT id, title, pillar, resource_type, access_level, download_count FROM resources ORDER BY download_count DESC LIMIT 6"
            ).fetchall()
        ]
        popular_courses = [
            dict(r) for r in conn.execute(
                """SELECT c.id, c.title, c.pillar, c.access_level, COUNT(e.id) AS enrollments
                   FROM courses c LEFT JOIN enrollments e ON e.course_id = c.id
                   GROUP BY c.id ORDER BY enrollments DESC LIMIT 6"""
            ).fetchall()
        ]
        recent_actions = [
            dict(r) for r in conn.execute(
                """SELECT a.id, a.action, a.target_type, a.target_id, a.details, a.created_at, u.username AS admin_username
                   FROM admin_actions a LEFT JOIN users u ON u.id = a.admin_id
                   ORDER BY a.created_at DESC LIMIT 15"""
            ).fetchall()
        ]

    return {
        "period": period,
        "metrics": metrics,
        "daily_views": daily_views,
        "popular_resources": popular_resources,
        "popular_courses": popular_courses,
        "recent_actions": recent_actions,
    }


@router.get("/users")
def list_users(request: Request, q: Optional[str] = None, premium_only: Optional[int] = None):
    require_role(request, "content_admin")
    sql = """SELECT u.id, u.username, u.email, u.full_name, u.role, u.is_active, u.created_at, u.last_active_at,
                    CASE WHEN EXISTS (
                        SELECT 1 FROM premium_access p
                        WHERE p.user_id = u.id AND p.status = 'active' AND (p.expires_at IS NULL OR p.expires_at > ?)
                    ) THEN 'ACTIVE' ELSE 'FREE' END AS premium_status,
                    (SELECT p.expires_at FROM premium_access p WHERE p.user_id = u.id AND p.status = 'active' ORDER BY p.id DESC LIMIT 1) AS premium_expires_at,
                    (SELECT COUNT(*) FROM enrollments e WHERE e.user_id = u.id) AS enrollment_count,
                    (SELECT COUNT(*) FROM downloads d WHERE d.user_id = u.id) AS download_count
             FROM users u WHERE 1=1"""
    params = [utc_iso()]
    if q:
        sql += " AND (u.username LIKE ? OR u.email LIKE ?)"
        params.extend([f"%{q}%", f"%{q}%"])
    sql += " ORDER BY u.created_at DESC"
    with get_db() as conn:
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
    if premium_only:
        rows = [r for r in rows if r["premium_status"] == "ACTIVE"]
    return rows


class PremiumGrantBody(BaseModel):
    expires_at: Optional[str] = None  # ISO string or null for Never
    reason: str = "Granted by administrator"


@router.post("/users/{user_id}/premium")
def grant_premium(user_id: int, body: PremiumGrantBody, request: Request):
    admin = require_role(request, "content_admin")
    require_csrf(request, admin)
    with get_db() as conn:
        target = conn.execute("SELECT id, username FROM users WHERE id = ?", (user_id,)).fetchone()
        if not target:
            raise HTTPException(status_code=404, detail="User not found.")
        conn.execute("UPDATE premium_access SET status = 'revoked' WHERE user_id = ? AND status = 'active'", (user_id,))
        exp = body.expires_at.strip() if body.expires_at and body.expires_at.strip() else None
        conn.execute(
            """INSERT INTO premium_access (user_id, status, granted_by, reason, granted_at, expires_at)
               VALUES (?, 'active', ?, ?, ?, ?)""",
            (user_id, admin["id"], body.reason.strip()[:200], utc_iso(), exp),
        )
        conn.execute(
            "INSERT INTO notifications (user_id, title, message, is_read, created_at) VALUES (?, ?, ?, 0, ?)",
            (user_id, "Premium Access Activated!", f"Your Code With Destiny premium access is now active. Expiration: {exp or 'Never'}.", utc_iso()),
        )
    log_admin_action(admin["id"], "GRANT_PREMIUM", "user", user_id, f"username={target['username']}, expires={exp or 'Never'}")
    return {"message": f"Premium access granted to {target['username']}."}


@router.delete("/users/{user_id}/premium")
def revoke_premium(user_id: int, request: Request):
    admin = require_role(request, "content_admin")
    require_csrf(request, admin)
    with get_db() as conn:
        target = conn.execute("SELECT id, username FROM users WHERE id = ?", (user_id,)).fetchone()
        if not target:
            raise HTTPException(status_code=404, detail="User not found.")
        conn.execute("UPDATE premium_access SET status = 'revoked' WHERE user_id = ? AND status = 'active'", (user_id,))
    log_admin_action(admin["id"], "REVOKE_PREMIUM", "user", user_id, f"username={target['username']}")
    return {"message": f"Premium access revoked for {target['username']}."}


@router.patch("/users/{user_id}/toggle-active")
def toggle_user_active(user_id: int, request: Request):
    admin = require_role(request, "super_admin")
    require_csrf(request, admin)
    if user_id == admin["id"]:
        raise HTTPException(status_code=400, detail="Cannot disable your own administrator account.")
    with get_db() as conn:
        u = conn.execute("SELECT id, username, is_active FROM users WHERE id = ?", (user_id,)).fetchone()
        if not u:
            raise HTTPException(status_code=404, detail="User not found.")
        new_state = 0 if u["is_active"] else 1
        conn.execute("UPDATE users SET is_active = ? WHERE id = ?", (new_state, user_id))
        if new_state == 0:
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
    log_admin_action(admin["id"], "TOGGLE_USER_ACTIVE", "user", user_id, f"username={u['username']}, active={bool(new_state)}")
    return {"is_active": bool(new_state)}


@router.post("/resources/upload")
async def upload_resource(
    request: Request,
    title: str = Form(...),
    description: str = Form(...),
    pillar: str = Form(...),
    resource_type: str = Form("notes"),
    category_slug: str = Form(""),
    difficulty: str = Form("Beginner"),
    access_level: str = Form("FREE"),
    tags: str = Form(""),
    is_featured: int = Form(0),
    file: UploadFile = File(...),
):
    admin = require_role(request, "content_admin")
    require_csrf(request, admin)

    if pillar not in ("programming", "ai", "cybersecurity"):
        raise HTTPException(status_code=400, detail="Invalid pillar.")
    access_upper = "PREMIUM" if access_level.upper() == "PREMIUM" else "FREE"

    orig_name = sanitize_filename(file.filename or "resource.pdf")
    ext = "." + orig_name.rsplit(".", 1)[-1].lower() if "." in orig_name else ""
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"File extension {ext or '(none)'} is not allowed.")

    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="File exceeds maximum upload size.")
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    unique_name = f"{uuid.uuid4().hex[:8]}_{orig_name}"
    target_dir = PRIVATE_UPLOADS_DIR if access_upper == "PREMIUM" else PUBLIC_UPLOADS_DIR
    dest = target_dir / unique_name
    dest.write_bytes(content)

    rel_path = f"{'private' if access_upper == 'PREMIUM' else 'public'}/{unique_name}"
    slug = f"{_slugify(title)}-{uuid.uuid4().hex[:5]}"
    tag_list = [t.strip() for t in tags.split(",") if t.strip()]
    now = utc_iso()

    with get_db() as conn:
        cur = conn.execute(
            """INSERT INTO resources
               (title, slug, description, pillar, resource_type, category_slug, tags_json, difficulty, file_name, stored_path, file_format, file_size_bytes, access_level, download_count, is_featured, is_published, is_demo, published_at, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, 1, 0, ?, ?)""",
            (
                title.strip()[:160], slug, description.strip()[:1000], pillar, resource_type,
                category_slug.strip(), json.dumps(tag_list), difficulty, orig_name, rel_path,
                ext.lstrip(".").upper() or "FILE", len(content), access_upper, int(bool(is_featured)), now, now,
            ),
        )
        rid = cur.lastrowid

    log_admin_action(admin["id"], "UPLOAD_RESOURCE", "resource", rid, f"title={title}, access={access_upper}")
    return {"id": rid, "slug": slug, "message": "Resource uploaded and published."}


class ResourceUpdateBody(BaseModel):
    access_level: Optional[str] = None
    is_published: Optional[int] = None
    is_featured: Optional[int] = None


@router.patch("/resources/{resource_id}")
def update_resource(resource_id: int, body: ResourceUpdateBody, request: Request):
    admin = require_role(request, "content_admin")
    require_csrf(request, admin)
    with get_db() as conn:
        r = conn.execute("SELECT * FROM resources WHERE id = ?", (resource_id,)).fetchone()
        if not r:
            raise HTTPException(status_code=404, detail="Resource not found.")
        new_access = (body.access_level.upper() if body.access_level else r["access_level"])
        new_pub = r["is_published"] if body.is_published is None else int(bool(body.is_published))
        new_feat = r["is_featured"] if body.is_featured is None else int(bool(body.is_featured))
        # Move physical file between public/private directories if access tier changed
        stored_path = r["stored_path"]
        if new_access != r["access_level"] and stored_path:
            fname = stored_path.split("/", 1)[-1]
            src_dir = PRIVATE_UPLOADS_DIR if r["access_level"] == "PREMIUM" else PUBLIC_UPLOADS_DIR
            dst_dir = PRIVATE_UPLOADS_DIR if new_access == "PREMIUM" else PUBLIC_UPLOADS_DIR
            src = src_dir / fname
            dst = dst_dir / fname
            if src.exists():
                dst.write_bytes(src.read_bytes())
                src.unlink(missing_ok=True)
            stored_path = f"{'private' if new_access == 'PREMIUM' else 'public'}/{fname}"
        conn.execute(
            "UPDATE resources SET access_level = ?, is_published = ?, is_featured = ?, stored_path = ? WHERE id = ?",
            (new_access, new_pub, new_feat, stored_path, resource_id),
        )
    log_admin_action(admin["id"], "UPDATE_RESOURCE", "resource", resource_id, f"access={new_access}, pub={new_pub}")
    return {"message": "Resource updated.", "access_level": new_access}


@router.delete("/resources/{resource_id}")
def delete_resource(resource_id: int, request: Request):
    admin = require_role(request, "content_admin")
    require_csrf(request, admin)
    with get_db() as conn:
        r = conn.execute("SELECT stored_path, title FROM resources WHERE id = ?", (resource_id,)).fetchone()
        if not r:
            raise HTTPException(status_code=404, detail="Resource not found.")
        if r["stored_path"]:
            fname = r["stored_path"].split("/", 1)[-1]
            base = PRIVATE_UPLOADS_DIR if r["stored_path"].startswith("private/") else PUBLIC_UPLOADS_DIR
            (base / fname).unlink(missing_ok=True)
        conn.execute("DELETE FROM resources WHERE id = ?", (resource_id,))
    log_admin_action(admin["id"], "DELETE_RESOURCE", "resource", resource_id, r["title"])
    return {"message": "Resource deleted."}


class CourseCreateBody(BaseModel):
    title: str
    pillar: str
    category_slug: str = ""
    difficulty: str = "Beginner"
    duration: str = "4 hours"
    description: str
    access_level: str = "FREE"
    thumbnail_color: str = "#6366f1"
    is_featured: int = 0


@router.post("/courses")
def create_course(body: CourseCreateBody, request: Request):
    admin = require_role(request, "content_admin")
    require_csrf(request, admin)
    now = utc_iso()
    slug = f"{_slugify(body.title)}-{uuid.uuid4().hex[:4]}"
    access = "PREMIUM" if body.access_level.upper() == "PREMIUM" else "FREE"
    with get_db() as conn:
        cur = conn.execute(
            """INSERT INTO courses (title, slug, pillar, category_slug, difficulty, duration, description, thumbnail_color, access_level, is_published, is_featured, is_demo, published_at, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, 0, ?, ?)""",
            (body.title.strip(), slug, body.pillar, body.category_slug, body.difficulty, body.duration, body.description.strip(), body.thumbnail_color, access, int(bool(body.is_featured)), now, now),
        )
        cid = cur.lastrowid
    log_admin_action(admin["id"], "CREATE_COURSE", "course", cid, body.title)
    return {"id": cid, "slug": slug, "message": "Course created."}


class CategoryCreateBody(BaseModel):
    pillar: str
    name: str
    description: str = ""


@router.post("/categories")
def create_category(body: CategoryCreateBody, request: Request):
    admin = require_role(request, "content_admin")
    require_csrf(request, admin)
    slug = _slugify(body.name)
    with get_db() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO categories (pillar, name, slug, description, icon, display_order) VALUES (?, ?, ?, ?, 'folder', 99)",
            (body.pillar, body.name.strip(), slug, body.description.strip()),
        )
    log_admin_action(admin["id"], "CREATE_CATEGORY", "category", slug, body.name)
    return {"message": "Category added.", "slug": slug}


class AnnouncementCreateBody(BaseModel):
    title: str
    message: str
    pillar: str = "general"


@router.post("/announcements")
def create_announcement(body: AnnouncementCreateBody, request: Request):
    admin = require_role(request, "content_admin")
    require_csrf(request, admin)
    with get_db() as conn:
        conn.execute(
            "INSERT INTO announcements (title, message, pillar, is_active, created_at) VALUES (?, ?, ?, 1, ?)",
            (body.title.strip()[:140], body.message.strip()[:600], body.pillar, utc_iso()),
        )
    log_admin_action(admin["id"], "CREATE_ANNOUNCEMENT", "announcement", "", body.title)
    return {"message": "Announcement published."}


class BlogCreateBody(BaseModel):
    title: str
    pillar: str = "general"
    summary: str
    content_markdown: str
    tags: str = ""


@router.post("/blog")
def create_blog_post(body: BlogCreateBody, request: Request):
    admin = require_role(request, "content_admin")
    require_csrf(request, admin)
    slug = f"{_slugify(body.title)}-{uuid.uuid4().hex[:4]}"
    tag_list = [t.strip() for t in body.tags.split(",") if t.strip()]
    with get_db() as conn:
        conn.execute(
            """INSERT INTO blog_posts (title, slug, pillar, summary, content_markdown, author, tags_json, is_published, published_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)""",
            (body.title.strip(), slug, body.pillar, body.summary.strip(), body.content_markdown.strip(), admin["username"], json.dumps(tag_list), utc_iso()),
        )
    log_admin_action(admin["id"], "CREATE_BLOG", "blog", slug, body.title)
    return {"message": "Article published.", "slug": slug}


@router.put("/settings")
def update_settings(body: dict[str, str], request: Request):
    admin = require_role(request, "super_admin")
    require_csrf(request, admin)
    with get_db() as conn:
        for k, v in body.items():
            if len(k) <= 60:
                conn.execute(
                    "INSERT INTO site_settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                    (k, str(v)[:1000]),
                )
    log_admin_action(admin["id"], "UPDATE_SETTINGS", "settings", "", f"keys={list(body.keys())}")
    return {"message": "Site settings saved."}


@router.get("/resources-all")
def admin_list_all_resources(request: Request):
    require_role(request, "content_admin")
    with get_db() as conn:
        rows = conn.execute("SELECT id, title, pillar, resource_type, file_format, file_size_bytes, access_level, download_count, is_featured, is_published, published_at FROM resources ORDER BY created_at DESC").fetchall()
    return [dict(r) for r in rows]
