"""Quizzes, coding challenges, defensive cybersecurity labs, projects, and saved playground projects."""
import json
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.db import get_db
from app.routers.content import _unlock_achievement, touch_streak
from app.security import get_current_user_optional, require_csrf, require_user, utc_iso

router = APIRouter(prefix="/api", tags=["practice"])


@router.get("/quizzes")
def list_quizzes(pillar: Optional[str] = None):
    sql = """SELECT q.*,
                    (SELECT COUNT(*) FROM quiz_questions qq WHERE qq.quiz_id = q.id) AS question_count
             FROM quizzes q WHERE q.is_published = 1"""
    params = []
    if pillar:
        sql += " AND q.pillar = ?"
        params.append(pillar)
    sql += " ORDER BY q.id DESC"
    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


@router.get("/quizzes/{quiz_id}")
def get_quiz(quiz_id: int):
    with get_db() as conn:
        q = conn.execute("SELECT * FROM quizzes WHERE id = ? AND is_published = 1", (quiz_id,)).fetchone()
        if not q:
            raise HTTPException(status_code=404, detail="Quiz not found.")
        questions = []
        for qq in conn.execute(
            "SELECT id, question_text, question_type, options_json, order_index FROM quiz_questions WHERE quiz_id = ? ORDER BY order_index",
            (quiz_id,),
        ).fetchall():
            d = dict(qq)
            d["options"] = json.loads(d.pop("options_json") or "[]")
            questions.append(d)
    res = dict(q)
    res["questions"] = questions
    return res


class QuizSubmitBody(BaseModel):
    answers: dict[str, List[int]]  # question_id -> selected option indices


@router.post("/quizzes/{quiz_id}/submit")
def submit_quiz(quiz_id: int, body: QuizSubmitBody, request: Request):
    user = get_current_user_optional(request)
    with get_db() as conn:
        qs = conn.execute(
            "SELECT id, question_text, options_json, correct_answers_json, explanation FROM quiz_questions WHERE quiz_id = ? ORDER BY order_index",
            (quiz_id,),
        ).fetchall()
        if not qs:
            raise HTTPException(status_code=404, detail="Quiz not found or has no questions.")

        score = 0
        details = []
        for q in qs:
            correct = sorted(json.loads(q["correct_answers_json"] or "[]"))
            chosen = sorted(body.answers.get(str(q["id"]), []))
            is_right = chosen == correct
            if is_right:
                score += 1
            details.append({
                "question_id": q["id"],
                "question_text": q["question_text"],
                "options": json.loads(q["options_json"] or "[]"),
                "chosen": chosen,
                "correct": correct,
                "is_correct": is_right,
                "explanation": q["explanation"],
            })
        total = len(qs)
        pct = round((score / total) * 100, 1) if total else 0

        if user:
            require_csrf(request, user)
            conn.execute(
                """INSERT INTO quiz_attempts (user_id, quiz_id, score, total_questions, percentage, answers_json, completed_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (user["id"], quiz_id, score, total, pct, json.dumps(body.answers), utc_iso()),
            )
            touch_streak(conn, user["id"])

    return {"score": score, "total_questions": total, "percentage": pct, "results": details}


@router.get("/challenges")
def list_challenges(request: Request, pillar: Optional[str] = None, difficulty: Optional[str] = None):
    user = get_current_user_optional(request)
    sql = "SELECT * FROM challenges WHERE is_published = 1"
    params = []
    if pillar:
        sql += " AND pillar = ?"
        params.append(pillar)
    if difficulty:
        sql += " AND difficulty = ?"
        params.append(difficulty)
    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
        done_ids = set()
        if user:
            done_ids = {
                r[0] for r in conn.execute(
                    "SELECT challenge_id FROM challenge_completions WHERE user_id = ?", (user["id"],)
                ).fetchall()
            }
        out = []
        for r in rows:
            d = dict(r)
            d["hints"] = json.loads(d.pop("hints_json") or "[]")
            d["completed"] = d["id"] in done_ids
            out.append(d)
    return out


@router.post("/challenges/{challenge_id}/complete")
def complete_challenge(challenge_id: int, request: Request):
    user = require_user(request)
    require_csrf(request, user)
    with get_db() as conn:
        c = conn.execute("SELECT id, pillar FROM challenges WHERE id = ?", (challenge_id,)).fetchone()
        if not c:
            raise HTTPException(status_code=404, detail="Challenge not found.")
        conn.execute(
            "INSERT OR IGNORE INTO challenge_completions (user_id, challenge_id, completed_at) VALUES (?, ?, ?)",
            (user["id"], challenge_id, utc_iso()),
        )
        _unlock_achievement(conn, user["id"], "first_challenge")
        if c["pillar"] == "programming":
            _unlock_achievement(conn, user["id"], "python_explorer")
        touch_streak(conn, user["id"])
    return {"message": "Challenge marked completed!"}


@router.get("/cyber-labs")
def list_cyber_labs(request: Request):
    user = get_current_user_optional(request)
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM cyber_labs WHERE is_published = 1 ORDER BY id").fetchall()
        done_ids = set()
        if user:
            done_ids = {
                r[0] for r in conn.execute(
                    "SELECT lab_id FROM cyber_lab_completions WHERE user_id = ?", (user["id"],)
                ).fetchall()
            }
        out = []
        for r in rows:
            d = dict(r)
            d.pop("correct_option", None)
            d["objectives"] = json.loads(d.pop("objectives_json") or "[]")
            d["options"] = json.loads(d.pop("options_json") or "[]")
            d["completed"] = d["id"] in done_ids
            out.append(d)
    return out


class LabSubmitBody(BaseModel):
    selected_option: int


@router.post("/cyber-labs/{lab_id}/submit")
def submit_cyber_lab(lab_id: int, body: LabSubmitBody, request: Request):
    user = get_current_user_optional(request)
    with get_db() as conn:
        lab = conn.execute("SELECT * FROM cyber_labs WHERE id = ? AND is_published = 1", (lab_id,)).fetchone()
        if not lab:
            raise HTTPException(status_code=404, detail="Lab not found.")
        correct = body.selected_option == lab["correct_option"]
        if correct and user:
            require_csrf(request, user)
            conn.execute(
                "INSERT OR IGNORE INTO cyber_lab_completions (user_id, lab_id, completed_at) VALUES (?, ?, ?)",
                (user["id"], lab_id, utc_iso()),
            )
            _unlock_achievement(conn, user["id"], "cyber_beginner")
            touch_streak(conn, user["id"])
    return {
        "correct": correct,
        "correct_option": lab["correct_option"],
        "explanation": lab["remediation_explanation"],
    }


@router.get("/projects")
def list_projects(request: Request, pillar: Optional[str] = None, featured: Optional[int] = None):
    user = get_current_user_optional(request)
    sql = "SELECT * FROM projects WHERE is_published = 1"
    params = []
    if pillar:
        sql += " AND pillar = ?"
        params.append(pillar)
    if featured is not None:
        sql += " AND is_featured = ?"
        params.append(featured)
    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
        done_ids = set()
        if user:
            done_ids = {
                r[0] for r in conn.execute(
                    "SELECT project_id FROM project_completions WHERE user_id = ?", (user["id"],)
                ).fetchall()
            }
        out = []
        for r in rows:
            d = dict(r)
            d["skills"] = json.loads(d.pop("skills_json") or "[]")
            d["objectives"] = json.loads(d.pop("objectives_json") or "[]")
            d["completed"] = d["id"] in done_ids
            out.append(d)
    return out


@router.post("/projects/{project_id}/complete")
def complete_project(project_id: int, request: Request):
    user = require_user(request)
    require_csrf(request, user)
    with get_db() as conn:
        p = conn.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if not p:
            raise HTTPException(status_code=404, detail="Project not found.")
        conn.execute(
            "INSERT OR IGNORE INTO project_completions (user_id, project_id, completed_at) VALUES (?, ?, ?)",
            (user["id"], project_id, utc_iso()),
        )
        _unlock_achievement(conn, user["id"], "first_project")
        touch_streak(conn, user["id"])
    return {"message": "Project marked completed!"}


class PlaygroundSaveBody(BaseModel):
    title: str
    html_code: str = ""
    css_code: str = ""
    js_code: str = ""


@router.get("/playground/projects")
def list_playground_projects(request: Request):
    user = require_user(request)
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM playground_projects WHERE user_id = ? ORDER BY updated_at DESC", (user["id"],)
        ).fetchall()
    return [dict(r) for r in rows]


@router.post("/playground/projects")
def save_playground_project(body: PlaygroundSaveBody, request: Request):
    user = require_user(request)
    require_csrf(request, user)
    title = body.title.strip()[:80] or "Untitled Playground"
    with get_db() as conn:
        cur = conn.execute(
            """INSERT INTO playground_projects (user_id, title, html_code, css_code, js_code, updated_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (user["id"], title, body.html_code[:30000], body.css_code[:30000], body.js_code[:30000], utc_iso()),
        )
        pid = cur.lastrowid
    return {"id": pid, "title": title, "message": "Playground project saved."}
