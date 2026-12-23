"""Categories, courses, lessons, progress, bookmarks, learning paths, reviews, comments, and certificates."""
from datetime import datetime, timedelta, timezone
import json
import secrets
from typing import Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.db import get_db
from app.security import (
    get_current_user_optional,
    has_resource_access,
    require_csrf,
    require_user,
    utc_iso,
)

router = APIRouter(prefix="/api", tags=["content"])


def _unlock_achievement(conn, user_id: int, code: str) -> None:
    row = conn.execute("SELECT id FROM achievements WHERE code = ?", (code,)).fetchone()
    if row:
        conn.execute(
            "INSERT OR IGNORE INTO user_achievements (user_id, achievement_id, unlocked_at) VALUES (?, ?, ?)",
            (user_id, row["id"], utc_iso()),
        )


def touch_streak(conn, user_id: int) -> None:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
    row = conn.execute(
        "SELECT current_streak, longest_streak, last_activity_date FROM learning_streaks WHERE user_id = ?",
        (user_id,),
    ).fetchone()
    if not row:
        conn.execute(
            "INSERT INTO learning_streaks (user_id, current_streak, longest_streak, last_activity_date) VALUES (?, 1, 1, ?)",
            (user_id, today),
        )
        return
    if row["last_activity_date"] == today:
        return
    new_streak = (row["current_streak"] + 1) if row["last_activity_date"] == yesterday else 1
    longest = max(new_streak, row["longest_streak"])
    conn.execute(
        "UPDATE learning_streaks SET current_streak = ?, longest_streak = ?, last_activity_date = ? WHERE user_id = ?",
        (new_streak, longest, today, user_id),
    )
    if new_streak >= 7:
        _unlock_achievement(conn, user_id, "streak_7")


@router.get("/categories")
def list_categories(pillar: Optional[str] = None):
    with get_db() as conn:
        if pillar:
            rows = conn.execute(
                "SELECT * FROM categories WHERE pillar = ? ORDER BY display_order, name", (pillar,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM categories ORDER BY pillar, display_order, name").fetchall()
    return [dict(r) for r in rows]


@router.get("/learning-paths")
def list_learning_paths(request: Request, pillar: Optional[str] = None):
    user = get_current_user_optional(request)
    with get_db() as conn:
        if pillar:
            rows = conn.execute(
                "SELECT * FROM learning_paths WHERE pillar = ? ORDER BY display_order", (pillar,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM learning_paths ORDER BY display_order").fetchall()

        results = []
        for r in rows:
            d = dict(r)
            d["steps"] = json.loads(d.pop("steps_json") or "[]")
            d["progress_percent"] = 0
            if user and d["linked_course_slug"]:
                c = conn.execute("SELECT id FROM courses WHERE slug = ?", (d["linked_course_slug"],)).fetchone()
                if c:
                    total = conn.execute("SELECT COUNT(*) FROM lessons WHERE course_id = ?", (c["id"],)).fetchone()[0]
                    done = conn.execute(
                        "SELECT COUNT(*) FROM lesson_progress WHERE user_id = ? AND course_id = ?",
                        (user["id"], c["id"]),
                    ).fetchone()[0]
                    d["progress_percent"] = round((done / total) * 100) if total else 0
            results.append(d)
    return results


@router.get("/courses")
def list_courses(
    request: Request,
    pillar: Optional[str] = None,
    difficulty: Optional[str] = None,
    access: Optional[str] = None,
    featured: Optional[int] = None,
    q: Optional[str] = None,
):
    user = get_current_user_optional(request)
    sql = """SELECT c.*,
                    (SELECT COUNT(*) FROM lessons l WHERE l.course_id = c.id) AS lesson_count,
                    (SELECT ROUND(AVG(rating), 1) FROM reviews rv WHERE rv.course_id = c.id AND rv.is_visible = 1) AS avg_rating,
                    (SELECT COUNT(*) FROM reviews rv WHERE rv.course_id = c.id AND rv.is_visible = 1) AS review_count
             FROM courses c
             WHERE c.is_published = 1"""
    params = []
    if pillar:
        sql += " AND c.pillar = ?"
        params.append(pillar)
    if difficulty:
        sql += " AND c.difficulty = ?"
        params.append(difficulty)
    if access:
        sql += " AND c.access_level = ?"
        params.append(access.upper())
    if featured is not None:
        sql += " AND c.is_featured = ?"
        params.append(featured)
    if q:
        sql += " AND (c.title LIKE ? OR c.description LIKE ?)"
        params.extend([f"%{q}%", f"%{q}%"])
    sql += " ORDER BY c.is_featured DESC, c.published_at DESC"

    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["objectives"] = json.loads(d.pop("objectives_json") or "[]")
            d["requirements"] = json.loads(d.pop("requirements_json") or "[]")
            d["can_access"] = has_resource_access(user, d["access_level"])
            d["progress_percent"] = 0
            d["enrolled"] = False
            if user:
                en = conn.execute(
                    "SELECT 1 FROM enrollments WHERE user_id = ? AND course_id = ?", (user["id"], d["id"])
                ).fetchone()
                d["enrolled"] = en is not None
                if d["lesson_count"]:
                    done = conn.execute(
                        "SELECT COUNT(*) FROM lesson_progress WHERE user_id = ? AND course_id = ?",
                        (user["id"], d["id"]),
                    ).fetchone()[0]
                    d["progress_percent"] = round((done / d["lesson_count"]) * 100)
            out.append(d)
    return out


@router.get("/courses/{slug}")
def get_course_detail(slug: str, request: Request):
    user = get_current_user_optional(request)
    with get_db() as conn:
        c = conn.execute("SELECT * FROM courses WHERE slug = ? AND is_published = 1", (slug,)).fetchone()
        if not c:
            raise HTTPException(status_code=404, detail="Course not found.")
        course = dict(c)
        course["objectives"] = json.loads(course.pop("objectives_json") or "[]")
        course["requirements"] = json.loads(course.pop("requirements_json") or "[]")
        can_access = has_resource_access(user, course["access_level"])
        course["can_access"] = can_access

        lessons = [
            dict(l)
            for l in conn.execute(
                "SELECT id, course_id, title, slug, order_index, duration_minutes, content_markdown, code_example, code_language, video_url, external_url, exercise_prompt FROM lessons WHERE course_id = ? ORDER BY order_index",
                (course["id"],),
            ).fetchall()
        ]

        # Do not leak premium lesson content to unauthorized callers
        if not can_access:
            for l in lessons:
                l["content_markdown"] = "Premium course content. Log in with an active premium account or message Code With Destiny via social media to request access."
                l["code_example"] = ""
                l["exercise_prompt"] = ""
                l["locked"] = True
        else:
            for l in lessons:
                l["locked"] = False

        completed_ids = set()
        bookmarked_lessons = set()
        enrolled = False
        cert = None
        if user:
            enrolled = conn.execute(
                "SELECT 1 FROM enrollments WHERE user_id = ? AND course_id = ?", (user["id"], course["id"])
            ).fetchone() is not None
            completed_ids = {
                r[0] for r in conn.execute(
                    "SELECT lesson_id FROM lesson_progress WHERE user_id = ? AND course_id = ?",
                    (user["id"], course["id"]),
                ).fetchall()
            }
            bookmarked_lessons = {
                r[0] for r in conn.execute(
                    "SELECT item_id FROM bookmarks WHERE user_id = ? AND item_type = 'lesson'", (user["id"],)
                ).fetchall()
            }
            cert_row = conn.execute(
                "SELECT certificate_code, issued_at FROM certificates WHERE user_id = ? AND course_id = ?",
                (user["id"], course["id"]),
            ).fetchone()
            cert = dict(cert_row) if cert_row else None

        for l in lessons:
            l["completed"] = l["id"] in completed_ids
            l["bookmarked"] = l["id"] in bookmarked_lessons

        total = len(lessons)
        done = len(completed_ids)
        course["lesson_count"] = total
        course["completed_lessons"] = done
        course["progress_percent"] = round((done / total) * 100) if total else 0
        course["enrolled"] = enrolled
        course["certificate"] = cert
        course["lessons"] = lessons

        course["reviews"] = [
            dict(r)
            for r in conn.execute(
                """SELECT rv.id, rv.rating, rv.comment, rv.created_at, u.username
                   FROM reviews rv JOIN users u ON u.id = rv.user_id
                   WHERE rv.course_id = ? AND rv.is_visible = 1
                   ORDER BY rv.created_at DESC""",
                (course["id"],),
            ).fetchall()
        ]
    return course


@router.post("/courses/{course_id}/enroll")
def enroll_course(course_id: int, request: Request):
    user = require_user(request)
    require_csrf(request, user)
    with get_db() as conn:
        c = conn.execute("SELECT id, title, pillar, access_level FROM courses WHERE id = ?", (course_id,)).fetchone()
        if not c:
            raise HTTPException(status_code=404, detail="Course not found.")
        if not has_resource_access(user, c["access_level"]):
            raise HTTPException(status_code=403, detail="Premium access is required to enroll in this course.")
        conn.execute(
            "INSERT OR IGNORE INTO enrollments (user_id, course_id, enrolled_at) VALUES (?, ?, ?)",
            (user["id"], course_id, utc_iso()),
        )
        _unlock_achievement(conn, user["id"], "first_course")
        if c["pillar"] == "ai":
            _unlock_achievement(conn, user["id"], "ai_explorer")
        touch_streak(conn, user["id"])
    return {"message": f"Enrolled in {c['title']}."}


@router.post("/lessons/{lesson_id}/complete")
def complete_lesson(lesson_id: int, request: Request):
    user = require_user(request)
    require_csrf(request, user)
    now = utc_iso()
    cert_code = None
    with get_db() as conn:
        l = conn.execute(
            """SELECT l.id, l.course_id, c.title AS course_title, c.pillar, c.access_level
               FROM lessons l JOIN courses c ON c.id = l.course_id
               WHERE l.id = ?""",
            (lesson_id,),
        ).fetchone()
        if not l:
            raise HTTPException(status_code=404, detail="Lesson not found.")
        if not has_resource_access(user, l["access_level"]):
            raise HTTPException(status_code=403, detail="Premium access required.")

        conn.execute(
            "INSERT OR IGNORE INTO enrollments (user_id, course_id, enrolled_at) VALUES (?, ?, ?)",
            (user["id"], l["course_id"], now),
        )
        conn.execute(
            "INSERT OR IGNORE INTO lesson_progress (user_id, course_id, lesson_id, completed_at) VALUES (?, ?, ?, ?)",
            (user["id"], l["course_id"], lesson_id, now),
        )
        conn.execute(
            "UPDATE enrollments SET last_lesson_id = ? WHERE user_id = ? AND course_id = ?",
            (lesson_id, user["id"], l["course_id"]),
        )
        _unlock_achievement(conn, user["id"], "first_lesson")
        if l["pillar"] == "programming":
            _unlock_achievement(conn, user["id"], "python_explorer")
        elif l["pillar"] == "ai":
            _unlock_achievement(conn, user["id"], "ai_explorer")

        total_user_lessons = conn.execute(
            "SELECT COUNT(*) FROM lesson_progress WHERE user_id = ?", (user["id"],)
        ).fetchone()[0]
        if total_user_lessons >= 10:
            _unlock_achievement(conn, user["id"], "ten_lessons")

        total_in_course = conn.execute(
            "SELECT COUNT(*) FROM lessons WHERE course_id = ?", (l["course_id"],)
        ).fetchone()[0]
        done_in_course = conn.execute(
            "SELECT COUNT(*) FROM lesson_progress WHERE user_id = ? AND course_id = ?",
            (user["id"], l["course_id"]),
        ).fetchone()[0]

        pct = round((done_in_course / total_in_course) * 100) if total_in_course else 0
        if total_in_course > 0 and done_in_course >= total_in_course:
            conn.execute(
                "UPDATE enrollments SET completed_at = ? WHERE user_id = ? AND course_id = ? AND completed_at IS NULL",
                (now, user["id"], l["course_id"]),
            )
            _unlock_achievement(conn, user["id"], "course_completed")
            existing_cert = conn.execute(
                "SELECT certificate_code FROM certificates WHERE user_id = ? AND course_id = ?",
                (user["id"], l["course_id"]),
            ).fetchone()
            if existing_cert:
                cert_code = existing_cert["certificate_code"]
            else:
                cert_code = f"CWD-{secrets.token_hex(4).upper()}"
                conn.execute(
                    """INSERT INTO certificates (certificate_code, user_id, course_id, student_name, course_title, issued_at)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (cert_code, user["id"], l["course_id"], user["full_name"] or user["username"], l["course_title"], now),
                )
        touch_streak(conn, user["id"])

    return {"message": "Lesson marked complete.", "progress_percent": pct, "certificate_code": cert_code}


class BookmarkBody(BaseModel):
    item_type: str  # lesson | course | resource
    item_id: int


@router.post("/bookmarks/toggle")
def toggle_bookmark(body: BookmarkBody, request: Request):
    user = require_user(request)
    require_csrf(request, user)
    if body.item_type not in ("lesson", "course", "resource"):
        raise HTTPException(status_code=400, detail="Invalid bookmark type.")
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM bookmarks WHERE user_id = ? AND item_type = ? AND item_id = ?",
            (user["id"], body.item_type, body.item_id),
        ).fetchone()
        if existing:
            conn.execute("DELETE FROM bookmarks WHERE id = ?", (existing["id"],))
            return {"bookmarked": False}
        conn.execute(
            "INSERT INTO bookmarks (user_id, item_type, item_id, created_at) VALUES (?, ?, ?, ?)",
            (user["id"], body.item_type, body.item_id, utc_iso()),
        )
        return {"bookmarked": True}


class ReviewBody(BaseModel):
    rating: int
    comment: str


@router.post("/courses/{course_id}/reviews")
def add_review(course_id: int, body: ReviewBody, request: Request):
    user = require_user(request)
    require_csrf(request, user)
    if not 1 <= body.rating <= 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5.")
    if len(body.comment.strip()) < 3:
        raise HTTPException(status_code=400, detail="Please enter a short review comment.")
    with get_db() as conn:
        conn.execute(
            """INSERT INTO reviews (course_id, user_id, rating, comment, is_visible, created_at)
               VALUES (?, ?, ?, ?, 1, ?)
               ON CONFLICT(course_id, user_id) DO UPDATE SET rating = excluded.rating, comment = excluded.comment""",
            (course_id, user["id"], body.rating, body.comment.strip()[:800], utc_iso()),
        )
    return {"message": "Review saved."}


class CommentBody(BaseModel):
    content: str


@router.get("/lessons/{lesson_id}/comments")
def list_comments(lesson_id: int):
    with get_db() as conn:
        rows = conn.execute(
            """SELECT c.id, c.content, c.created_at, u.username
               FROM comments c JOIN users u ON u.id = c.user_id
               WHERE c.lesson_id = ? AND c.is_visible = 1
               ORDER BY c.created_at DESC""",
            (lesson_id,),
        ).fetchall()
    return [dict(r) for r in rows]


@router.post("/lessons/{lesson_id}/comments")
def add_comment(lesson_id: int, body: CommentBody, request: Request):
    user = require_user(request)
    require_csrf(request, user)
    if len(body.content.strip()) < 2:
        raise HTTPException(status_code=400, detail="Comment cannot be empty.")
    with get_db() as conn:
        conn.execute(
            "INSERT INTO comments (lesson_id, user_id, content, is_visible, created_at) VALUES (?, ?, ?, 1, ?)",
            (lesson_id, user["id"], body.content.strip()[:1000], utc_iso()),
        )
    return {"message": "Question posted."}


@router.get("/certificates/verify/{code}")
def verify_certificate(code: str):
    with get_db() as conn:
        row = conn.execute(
            "SELECT certificate_code, student_name, course_title, issued_at FROM certificates WHERE certificate_code = ?",
            (code.strip().upper(),),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Certificate code not found.")
    return {"valid": True, "certificate": dict(row)}
