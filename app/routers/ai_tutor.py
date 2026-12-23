"""Code With Destiny AI Tutor with local RAG over platform courses, lessons, resources, and labs."""
import json
import re
from typing import List

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.config import AI_API_BASE_URL, AI_API_KEY, AI_MODEL, AI_PROVIDER, AI_RATE_LIMIT_PER_MIN
from app.db import get_db
from app.security import check_rate_limit, get_current_user_optional, utc_iso

router = APIRouter(prefix="/api/ai", tags=["ai"])

VALID_MODES = {
    "explain": "Explain technical concepts simply with examples.",
    "hint": "Give step-by-step hints without revealing the final solution immediately.",
    "quiz": "Generate practice questions to test understanding.",
    "summarize": "Summarize key points from lessons and study notes.",
    "debug": "Help diagnose and understand coding errors systematically.",
    "practice": "Suggest hands-on exercises aligned to the topic.",
    "study_plan": "Organize a clear step-by-step study schedule.",
    "cyber_tutor": "Explain defensive, legal, and ethical cybersecurity concepts.",
}


def _tokenize(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]{2,}", text.lower()) if w not in {"the", "and", "for", "with", "how", "what", "can", "you", "this", "that"}}


def retrieve_knowledge(query: str, limit: int = 4) -> List[dict]:
    """Retrieve matching snippets from Code With Destiny's live database (local RAG)."""
    q_words = _tokenize(query)
    if not q_words:
        return []
    candidates = []
    with get_db() as conn:
        for l in conn.execute(
            """SELECT l.title, l.content_markdown, c.title AS course_title, c.slug AS course_slug, c.pillar, c.access_level
               FROM lessons l JOIN courses c ON c.id = l.course_id
               WHERE c.is_published = 1 AND c.access_level = 'FREE'"""
        ).fetchall():
            hay = f"{l['title']} {l['course_title']} {l['content_markdown']}"
            overlap = len(q_words & _tokenize(hay))
            if overlap > 0:
                candidates.append({
                    "score": overlap + (2 if l["title"].lower() in query.lower() else 0),
                    "type": "Lesson",
                    "title": f"{l['course_title']} — {l['title']}",
                    "pillar": l["pillar"],
                    "slug": f"/courses/{l['course_slug']}",
                    "excerpt": l["content_markdown"][:220],
                })
        for r in conn.execute(
            "SELECT title, description, pillar, resource_type, access_level FROM resources WHERE is_published = 1"
        ).fetchall():
            hay = f"{r['title']} {r['description']}"
            overlap = len(q_words & _tokenize(hay))
            if overlap > 0:
                candidates.append({
                    "score": overlap,
                    "type": r["resource_type"].replace("_", " ").title(),
                    "title": r["title"],
                    "pillar": r["pillar"],
                    "slug": "/resources",
                    "excerpt": r["description"][:200],
                })
        for lab in conn.execute(
            "SELECT title, description, category, remediation_explanation FROM cyber_labs WHERE is_published = 1"
        ).fetchall():
            hay = f"{lab['title']} {lab['description']} {lab['category']}"
            overlap = len(q_words & _tokenize(hay))
            if overlap > 0:
                candidates.append({
                    "score": overlap,
                    "type": "Cybersecurity Lab",
                    "title": lab["title"],
                    "pillar": "cybersecurity",
                    "slug": "/cyber-lab",
                    "excerpt": lab["description"][:200],
                })
    candidates.sort(key=lambda x: x["score"], reverse=True)
    return candidates[:limit]


def _compose_local_response(mode: str, prompt: str, sources: List[dict]) -> str:
    source_block = ""
    if sources:
        source_lines = [f"- **{s['title']}** ({s['type']}): {s['excerpt']}" for s in sources]
        source_block = "\n\n**Matched from Code With Destiny Knowledge Base:**\n" + "\n".join(source_lines)

    if mode == "hint":
        return (
            f"Let's work through **\"{prompt[:100]}\"** step by step without giving away the answer:\n"
            "1. Identify the exact input and expected output.\n"
            "2. Break the logic into one small condition, loop, or helper step.\n"
            "3. Test with a tiny example (like an empty list or single value)."
            + source_block
        )
    if mode == "quiz":
        topic = sources[0]["title"] if sources else prompt[:60]
        return (
            f"Quick practice check on **{topic}**:\n"
            "1. How would you explain the core concept in one simple sentence to a beginner?\n"
            "2. What common mistake causes bugs or security issues in this area?\n"
            "3. Can you write or sketch a minimal working example?"
            + source_block
        )
    if mode == "summarize":
        if sources:
            return "Here is a concise summary of the matching platform material:" + source_block
        return f"No exact lesson notes matched \"{prompt[:80]}\" yet. Try searching with keywords like `Python`, `loops`, `RAG`, `SQL`, or `logs`."
    if mode == "debug":
        return (
            f"Debugging checklist for **\"{prompt[:100]}\"**:\n"
            "1. Read the final line of the traceback/error message first.\n"
            "2. Check variable types, spelling, indentation, and null/empty values.\n"
            "3. Isolate the smallest snippet that reproduces the bug and print intermediate values."
            + source_block
        )
    if mode == "practice":
        return (
            f"Suggested practice for **\"{prompt[:100]}\"**:\n"
            "1. Reproduce the example from scratch in the Coding Playground.\n"
            "2. Add one edge case (empty input, invalid type, or unexpected value).\n"
            "3. Complete a related challenge in the Challenges section."
            + source_block
        )
    if mode == "study_plan":
        return (
            f"Focused 5-day study plan for **\"{prompt[:80]}\"**:\n"
            "- **Day 1:** Read the core lesson notes & download the offline PDF.\n"
            "- **Day 2:** Code along with the examples and run variations.\n"
            "- **Day 3:** Complete 1–2 related coding challenges or a defensive lab.\n"
            "- **Day 4:** Take the matching quiz and review any wrong answers.\n"
            "- **Day 5:** Build a tiny mini-project summarizing what you learned."
            + source_block
        )
    if mode == "cyber_tutor":
        return (
            "Defensive Security Perspective (authorized & ethical learning only):\n"
            "- Start with the **CIA Triad** (Confidentiality, Integrity, Availability).\n"
            "- Always verify you have explicit permission before testing any system.\n"
            "- Prioritize preventive controls: input validation, parameterized queries, MFA, least privilege, and structured log monitoring."
            + source_block
        )
    # default explain
    if sources:
        return (
            f"Here is a grounded explanation based on Code With Destiny's content for **\"{prompt[:100]}\"**:"
            + source_block
            + "\n\nTip: Switch modes (`Hint`, `Quiz Me`, `Debug`, or `Study Plan`) to practice actively."
        )
    return (
        f"I searched the Code With Destiny knowledge base for **\"{prompt[:100]}\"** and found no direct lesson match yet.\n"
        "Try mentioning topics like `Python loops`, `variables`, `prompt engineering`, `RAG`, `SQL injection`, `logs`, or `cookies`.\n\n"
        "_Note: Running in built-in Local RAG mode. Set `AI_PROVIDER=openai_compatible`, `AI_API_BASE_URL`, and `AI_API_KEY` on the backend to connect a live LLM provider._"
    )


class AIAskBody(BaseModel):
    mode: str = "explain"
    prompt: str


@router.get("/modes")
def list_modes():
    return {
        "provider_mode": "external_llm" if (AI_PROVIDER == "openai_compatible" and AI_API_KEY and AI_API_BASE_URL) else "local_rag",
        "modes": [{"id": k, "description": v} for k, v in VALID_MODES.items()],
    }


@router.post("/ask")
def ask_ai(body: AIAskBody, request: Request):
    user = get_current_user_optional(request)
    ip = request.client.host if request.client else "unknown"
    check_rate_limit(f"ai:{user['id'] if user else ip}", max_requests=AI_RATE_LIMIT_PER_MIN, window_seconds=60)

    mode = body.mode if body.mode in VALID_MODES else "explain"
    prompt = body.prompt.strip()[:1200]
    if len(prompt) < 2:
        return {"mode": mode, "response": "Please enter a question or topic to explore.", "sources": [], "engine": "local_rag"}

    sources = retrieve_knowledge(prompt)
    engine = "local_rag"
    response_text = _compose_local_response(mode, prompt, sources)

    # Modular external LLM integration (server-side only, never exposes API key)
    if AI_PROVIDER == "openai_compatible" and AI_API_KEY and AI_API_BASE_URL:
        try:
            import httpx
            ctx = "\n".join(f"[{s['type']}] {s['title']}: {s['excerpt']}" for s in sources)
            sys_msg = (
                f"You are Code With Destiny AI, a helpful tutor. Mode: {mode} ({VALID_MODES[mode]}). "
                "Always emphasize legal, ethical, and defensive cybersecurity. Ground answers in the context below when relevant.\n"
                f"Context:\n{ctx}"
            )
            r = httpx.post(
                f"{AI_API_BASE_URL.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {AI_API_KEY}", "Content-Type": "application/json"},
                json={"model": AI_MODEL, "messages": [{"role": "system", "content": sys_msg}, {"role": "user", "content": prompt}], "max_tokens": 500},
                timeout=20.0,
            )
            if r.status_code == 200:
                data = r.json()
                response_text = data["choices"][0]["message"]["content"]
                engine = f"external:{AI_MODEL}"
        except Exception:
            pass  # Gracefully fall back to local RAG response

    with get_db() as conn:
        conn.execute(
            """INSERT INTO ai_conversations (user_id, mode, prompt, response, sources_json, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (user["id"] if user else None, mode, prompt, response_text, json.dumps(sources), utc_iso()),
        )

    return {"mode": mode, "response": response_text, "sources": sources, "engine": engine}
