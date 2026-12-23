"""Main FastAPI entry point for Code With Destiny."""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles

from app.config import APP_NAME, STATIC_DIR
from app.db import get_db, init_db
from app.routers import admin, ai_tutor, auth, content, growth, practice, resources
from app.seed import seed_all


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    seed_all()
    yield


app = FastAPI(title=APP_NAME, version="1.0.0", lifespan=lifespan)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


# Include API routers
app.include_router(auth.router)
app.include_router(content.router)
app.include_router(resources.router)
app.include_router(practice.router)
app.include_router(ai_tutor.router)
app.include_router(growth.router)
app.include_router(admin.router)

# Static assets only (storage/private_uploads is NEVER mounted!)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/manifest.json", include_in_schema=False)
def pwa_manifest():
    return FileResponse(str(STATIC_DIR / "manifest.json"), media_type="application/manifest+json")


@app.get("/sw.js", include_in_schema=False)
def service_worker():
    return FileResponse(
        str(STATIC_DIR / "sw.js"),
        media_type="application/javascript",
        headers={"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"},
    )


@app.get("/favicon.svg", include_in_schema=False)
def favicon():
    return FileResponse(str(STATIC_DIR / "favicon.svg"), media_type="image/svg+xml")


@app.get("/robots.txt", include_in_schema=False)
def robots_txt():
    return PlainTextResponse("User-agent: *\nAllow: /\nDisallow: /admin\nDisallow: /api/admin/\nSitemap: /sitemap.xml\n")


@app.get("/sitemap.xml", include_in_schema=False)
def sitemap_xml(request: Request):
    base = str(request.base_url).rstrip("/")
    urls = ["/", "/courses", "/resources", "/paths", "/challenges", "/cyber-lab", "/playground", "/projects", "/ai", "/blog", "/how-to-access", "/verify-certificate"]
    with get_db() as conn:
        for r in conn.execute("SELECT slug FROM courses WHERE is_published = 1").fetchall():
            urls.append(f"/courses/{r['slug']}")
        for r in conn.execute("SELECT slug FROM blog_posts WHERE is_published = 1").fetchall():
            urls.append(f"/blog/{r['slug']}")
    items = "\n".join(f"  <url><loc>{base}{u}</loc></url>" for u in urls)
    xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{items}\n</urlset>'
    return Response(content=xml, media_type="application/xml")


@app.get("/api/health")
def health():
    return {"status": "ok", "app": APP_NAME}

@app.get("/googleb445833a6e65bd97.html", include_in_schema=False)
def google_verify():
    return PlainTextResponse("google-site-verification: googleb445833a6e65bd97.html")
@app.get("/{full_path:path}", include_in_schema=False)
def spa_fallback(full_path: str):
    if full_path.startswith("api/"):
        return Response(content='{"detail":"Not found"}', status_code=404, media_type="application/json")
    return FileResponse(str(STATIC_DIR / "index.html"))
