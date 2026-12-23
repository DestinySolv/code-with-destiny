"""Authentication, first-admin setup, and user profile routes."""
from typing import Optional

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel

from app.db import get_db
from app.security import (
    check_rate_limit,
    create_session,
    destroy_session,
    get_current_user_optional,
    hash_password,
    require_csrf,
    require_user,
    utc_iso,
    validate_password_strength,
    validate_email,
    validate_username,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


class RegisterBody(BaseModel):
    username: str
    email: str
    password: str
    full_name: str = ""


class LoginBody(BaseModel):
    identifier: str  # username or email
    password: str


class ProfileUpdateBody(BaseModel):
    full_name: str = ""
    bio: str = ""
    is_profile_public: bool = True


def _has_super_admin() -> bool:
    with get_db() as conn:
        row = conn.execute("SELECT 1 FROM users WHERE role = 'super_admin' LIMIT 1").fetchone()
        return row is not None


@router.get("/setup-status")
def setup_status():
    return {"needs_admin_setup": not _has_super_admin()}


@router.post("/setup-admin")
def setup_first_admin(body: RegisterBody, request: Request, response: Response):
    """Protected one-time initial administrator creation. Permanently disabled once any super_admin exists."""
    ip = request.client.host if request.client else "unknown"
    check_rate_limit(f"setup_admin:{ip}", max_requests=5, window_seconds=300)

    if _has_super_admin():
        raise HTTPException(status_code=403, detail="Initial administrator account has already been configured.")

    username = body.username.strip()
    if err := validate_username(username):
        raise HTTPException(status_code=400, detail=err)
    if err := validate_email(body.email):
        raise HTTPException(status_code=400, detail=err)
    if err := validate_password_strength(body.password):
        raise HTTPException(status_code=400, detail=err)

    now = utc_iso()
    with get_db() as conn:
        exists = conn.execute("SELECT 1 FROM users WHERE role = 'super_admin' LIMIT 1").fetchone()
        if exists:
            raise HTTPException(status_code=403, detail="Administrator already exists.")
        dup = conn.execute("SELECT 1 FROM users WHERE username = ? OR email = ?", (username, body.email)).fetchone()
        if dup:
            raise HTTPException(status_code=409, detail="Username or email already registered.")
        cur = conn.execute(
            """INSERT INTO users (username, email, password_hash, full_name, bio, role, is_active, is_profile_public, created_at, last_active_at)
               VALUES (?, ?, ?, ?, ?, 'super_admin', 1, 1, ?, ?)""",
            (username, body.email, hash_password(body.password), body.full_name.strip() or username, "Founder & Administrator", now, now),
        )
        user_id = cur.lastrowid
        conn.execute("INSERT OR IGNORE INTO learning_streaks (user_id, current_streak, longest_streak) VALUES (?, 0, 0)", (user_id,))

    csrf = create_session(response, user_id, request)
    return {"message": "Administrator account created.", "csrf_token": csrf, "role": "super_admin"}


@router.post("/register")
def register(body: RegisterBody, request: Request, response: Response):
    ip = request.client.host if request.client else "unknown"
    check_rate_limit(f"register:{ip}", max_requests=10, window_seconds=60)

    username = body.username.strip()
    if err := validate_username(username):
        raise HTTPException(status_code=400, detail=err)
    if err := validate_email(body.email):
        raise HTTPException(status_code=400, detail=err)
    if err := validate_password_strength(body.password):
        raise HTTPException(status_code=400, detail=err)

    now = utc_iso()
    with get_db() as conn:
        dup = conn.execute("SELECT 1 FROM users WHERE username = ? OR email = ?", (username, body.email)).fetchone()
        if dup:
            raise HTTPException(status_code=409, detail="Username or email is already registered.")
        cur = conn.execute(
            """INSERT INTO users (username, email, password_hash, full_name, role, is_active, is_profile_public, created_at, last_active_at)
               VALUES (?, ?, ?, ?, 'student', 1, 1, ?, ?)""",
            (username, body.email, hash_password(body.password), body.full_name.strip() or username, now, now),
        )
        user_id = cur.lastrowid
        conn.execute("INSERT OR IGNORE INTO learning_streaks (user_id, current_streak, longest_streak) VALUES (?, 0, 0)", (user_id,))
        conn.execute(
            """INSERT INTO notifications (user_id, title, message, is_read, created_at)
               VALUES (?, ?, ?, 0, ?)""",
            (user_id, "Welcome to Code With Destiny!", "Start a free course or download study notes for offline learning.", now),
        )

    csrf = create_session(response, user_id, request)
    return {"message": "Account created successfully.", "username": username, "csrf_token": csrf}


@router.post("/login")
def login(body: LoginBody, request: Request, response: Response):
    ip = request.client.host if request.client else "unknown"
    check_rate_limit(f"login:{ip}", max_requests=15, window_seconds=60)

    ident = body.identifier.strip()
    with get_db() as conn:
        user = conn.execute(
            "SELECT id, username, email, password_hash, role, is_active FROM users WHERE username = ? OR email = ?",
            (ident, ident),
        ).fetchone()
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid username/email or password.")
    if not user["is_active"]:
        raise HTTPException(status_code=403, detail="This account has been disabled.")

    csrf = create_session(response, user["id"], request)
    return {"message": "Logged in.", "username": user["username"], "role": user["role"], "csrf_token": csrf}


@router.post("/logout")
def logout(request: Request, response: Response):
    destroy_session(request, response)
    return {"message": "Logged out."}


@router.get("/me")
def me(request: Request):
    user = get_current_user_optional(request)
    if not user:
        return {"authenticated": False, "user": None}
    return {"authenticated": True, "user": user}


@router.put("/profile")
def update_profile(body: ProfileUpdateBody, request: Request):
    user = require_user(request)
    require_csrf(request, user)
    with get_db() as conn:
        conn.execute(
            "UPDATE users SET full_name = ?, bio = ?, is_profile_public = ? WHERE id = ?",
            (body.full_name.strip()[:80], body.bio.strip()[:500], int(body.is_profile_public), user["id"]),
        )
    return {"message": "Profile updated."}


@router.get("/dashboard")
def student_dashboard(request: Request):
    user = require_user(request)
    uid = user["id"]
    with get_db() as conn:
        enrolled_rows = conn.execute(
            """SELECT c.id, c.title, c.slug, c.pillar, c.difficulty, c.thumbnail_color, c.access_level,
                      e.enrolled_at, e.last_lesson_id, e.completed_at,
                      (SELECT COUNT(*) FROM lessons l WHERE l.course_id = c.id) AS total_lessons,
                      (SELECT COUNT(*) FROM lesson_progress lp WHERE lp.user_id = ? AND lp.course_id = c.id) AS completed_lessons
               FROM enrollments e
               JOIN courses c ON c.id = e.course_id
               WHERE e.user_id = ?
               ORDER BY e.enrolled_at DESC""",
            (uid, uid),
        ).fetchall()
        enrolled = []
        for r in enrolled_rows:
            d = dict(r)
            total = d["total_lessons"] or 0
            done = d["completed_lessons"] or 0
            d["progress_percent"] = round((done / total) * 100) if total else 0
            enrolled.append(d)

        downloads = [
            dict(r)
            for r in conn.execute(
                """SELECT d.id, d.downloaded_at, r.id AS resource_id, r.title, r.slug, r.file_format, r.pillar, r.access_level
                   FROM downloads d
                   JOIN resources r ON r.id = d.resource_id
                   WHERE d.user_id = ?
                   ORDER BY d.downloaded_at DESC
                   LIMIT 30""",
                (uid,),
            ).fetchall()
        ]

        bookmarks = [
            dict(r)
            for r in conn.execute(
                """SELECT b.id, b.item_type, b.item_id, b.created_at,
                          CASE
                            WHEN b.item_type = 'course' THEN (SELECT title FROM courses WHERE id = b.item_id)
                            WHEN b.item_type = 'lesson' THEN (SELECT title FROM lessons WHERE id = b.item_id)
                            WHEN b.item_type = 'resource' THEN (SELECT title FROM resources WHERE id = b.item_id)
                          END AS item_title,
                          CASE
                            WHEN b.item_type = 'course' THEN (SELECT slug FROM courses WHERE id = b.item_id)
                            WHEN b.item_type = 'resource' THEN (SELECT slug FROM resources WHERE id = b.item_id)
                            ELSE NULL
                          END AS item_slug
                   FROM bookmarks b
                   WHERE b.user_id = ?
                   ORDER BY b.created_at DESC""",
                (uid,),
            ).fetchall()
        ]

        achievements = [
            dict(r)
            for r in conn.execute(
                """SELECT a.code, a.title, a.description, a.icon, a.pillar, ua.unlocked_at
                   FROM user_achievements ua
                   JOIN achievements a ON a.id = ua.achievement_id
                   WHERE ua.user_id = ?
                   ORDER BY ua.unlocked_at DESC""",
                (uid,),
            ).fetchall()
        ]

        streak_row = conn.execute(
            "SELECT current_streak, longest_streak, last_activity_date FROM learning_streaks WHERE user_id = ?",
            (uid,),
        ).fetchone()
        streak = dict(streak_row) if streak_row else {"current_streak": 0, "longest_streak": 0, "last_activity_date": None}

        notifications = [
            dict(r)
            for r in conn.execute(
                "SELECT id, title, message, is_read, created_at FROM notifications WHERE user_id = ? ORDER BY created_at DESC LIMIT 20",
                (uid,),
            ).fetchall()
        ]

        certificates = [
            dict(r)
            for r in conn.execute(
                "SELECT certificate_code, course_title, student_name, issued_at FROM certificates WHERE user_id = ? ORDER BY issued_at DESC",
                (uid,),
            ).fetchall()
        ]

        quiz_history = [
            dict(r)
            for r in conn.execute(
                """SELECT qa.id, q.title AS quiz_title, qa.score, qa.total_questions, qa.percentage, qa.completed_at
                   FROM quiz_attempts qa
                   JOIN quizzes q ON q.id = qa.quiz_id
                   WHERE qa.user_id = ?
                   ORDER BY qa.completed_at DESC
                   LIMIT 15""",
                (uid,),
            ).fetchall()
        ]

    return {
        "user": user,
        "enrolled_courses": enrolled,
        "downloads": downloads,
        "bookmarks": bookmarks,
        "achievements": achievements,
        "streak": streak,
        "notifications": notifications,
        "certificates": certificates,
        "quiz_history": quiz_history,
    }


@router.get("/public-profile/{username}")
def public_profile(username: str):
    with get_db() as conn:
        u = conn.execute(
            "SELECT id, username, full_name, bio, is_profile_public, created_at FROM users WHERE username = ? AND is_active = 1",
            (username,),
        ).fetchone()
        if not u:
            raise HTTPException(status_code=404, detail="User not found.")
        if not u["is_profile_public"]:
            return {"username": u["username"], "is_private": True}
        uid = u["id"]
        completed = [
            dict(r)
            for r in conn.execute(
                """SELECT c.title, c.slug, c.pillar, e.completed_at
                   FROM enrollments e JOIN courses c ON c.id = e.course_id
                   WHERE e.user_id = ? AND e.completed_at IS NOT NULL""",
                (uid,),
            ).fetchall()
        ]
        achievements = [
            dict(r)
            for r in conn.execute(
                """SELECT a.title, a.description, a.icon, ua.unlocked_at
                   FROM user_achievements ua JOIN achievements a ON a.id = ua.achievement_id
                   WHERE ua.user_id = ?""",
                (uid,),
            ).fetchall()
        ]
        projects = [
            dict(r)
            for r in conn.execute(
                """SELECT p.title, p.pillar, pc.completed_at
                   FROM project_completions pc JOIN projects p ON p.id = pc.project_id
                   WHERE pc.user_id = ?""",
                (uid,),
            ).fetchall()
        ]
    return {
        "username": u["username"],
        "full_name": u["full_name"],
        "bio": u["bio"],
        "member_since": u["created_at"],
        "completed_courses": completed,
        "achievements": achievements,
        "completed_projects": projects,
    }
