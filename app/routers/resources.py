"""Notes, cheat sheets, study guides, search/filter, and protected offline downloads."""
import json
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse

from app.config import PRIVATE_UPLOADS_DIR, PUBLIC_UPLOADS_DIR
from app.db import get_db
from app.security import get_current_user_optional, has_resource_access, utc_iso

router = APIRouter(prefix="/api/resources", tags=["resources"])


def _resolve_resource_file(stored_path: str) -> Path:
    if not stored_path or ".." in stored_path:
        raise HTTPException(status_code=404, detail="File not available.")
    if stored_path.startswith("private/"):
        base = PRIVATE_UPLOADS_DIR
        rel = stored_path[len("private/"):]
    elif stored_path.startswith("public/"):
        base = PUBLIC_UPLOADS_DIR
        rel = stored_path[len("public/"):]
    else:
        raise HTTPException(status_code=404, detail="Invalid storage path.")
    target = (base / rel).resolve()
    if base.resolve() not in target.parents or not target.exists():
        raise HTTPException(status_code=404, detail="File not found on server.")
    return target


@router.get("")
def list_resources(
    request: Request,
    pillar: Optional[str] = None,
    resource_type: Optional[str] = None,
    difficulty: Optional[str] = None,
    access: Optional[str] = None,
    featured: Optional[int] = None,
    q: Optional[str] = None,
):
    user = get_current_user_optional(request)
    sql = "SELECT * FROM resources WHERE is_published = 1"
    params = []
    if pillar:
        sql += " AND pillar = ?"
        params.append(pillar)
    if resource_type:
        sql += " AND resource_type = ?"
        params.append(resource_type)
    if difficulty:
        sql += " AND difficulty = ?"
        params.append(difficulty)
    if access:
        sql += " AND access_level = ?"
        params.append(access.upper())
    if featured is not None:
        sql += " AND is_featured = ?"
        params.append(featured)
    if q:
        sql += " AND (title LIKE ? OR description LIKE ? OR tags_json LIKE ?)"
        params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])
    sql += " ORDER BY is_featured DESC, published_at DESC"

    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d.pop("stored_path", None)  # never expose internal storage paths
            d["tags"] = json.loads(d.pop("tags_json") or "[]")
            d["can_download"] = has_resource_access(user, d["access_level"])
            out.append(d)
    return out


@router.get("/{resource_id}/download")
def download_resource(resource_id: int, request: Request):
    """Stream resource file with server-side authorization and download history tracking."""
    user = get_current_user_optional(request)
    with get_db() as conn:
        r = conn.execute(
            "SELECT id, title, file_name, stored_path, access_level, is_published FROM resources WHERE id = ?",
            (resource_id,),
        ).fetchone()
        if not r or not r["is_published"]:
            raise HTTPException(status_code=404, detail="Resource not found.")

        is_premium = r["access_level"].upper() == "PREMIUM"
        if is_premium and not has_resource_access(user, "PREMIUM"):
            raise HTTPException(
                status_code=403,
                detail="Premium access required. Log in with an active premium account or visit 'How to Get Access'.",
            )

        file_path = _resolve_resource_file(r["stored_path"])
        ip = request.client.host if request.client else "unknown"
        conn.execute(
            "INSERT INTO downloads (user_id, resource_id, downloaded_at, ip_address) VALUES (?, ?, ?, ?)",
            (user["id"] if user else None, resource_id, utc_iso(), ip),
        )
        conn.execute("UPDATE resources SET download_count = download_count + 1 WHERE id = ?", (resource_id,))

    headers = {
        "Content-Disposition": f'attachment; filename="{r["file_name"] or file_path.name}"',
        "Cache-Control": "no-store, private" if is_premium else "public, max-age=3600",
        "X-Content-Type-Options": "nosniff",
    }
    return FileResponse(path=str(file_path), headers=headers, media_type="application/octet-stream")
