"""Naap API and web app (one process, one port)."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse

from . import __version__, db
from .config import get_settings
from .providers import get_providers
from .routers import records, system, voice
from .seed import seed_if_empty

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("naap")
STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    db.init_db()
    if settings.seed_demo_data and seed_if_empty():
        log.info("Seeded demo shop data")
    status = get_providers().status()
    log.info("Speech-to-text: %s | Understanding: %s | Voice: %s",
             status["stt"]["label"], status["llm"]["label"], status["tts"]["label"])
    log.info("Naap %s ready on port 3000", __version__)
    yield


app = FastAPI(title="Naap API", version=__version__, lifespan=lifespan,
              docs_url="/api/docs", openapi_url="/api/openapi.json")
app.include_router(system.router)
app.include_router(voice.router)
app.include_router(records.router)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    response.headers.setdefault("Permissions-Policy", "microphone=(self), camera=(), geolocation=()")
    if not request.url.path.startswith("/api/docs"):
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data: blob:; media-src 'self' blob: data:; "
            "style-src 'self' 'unsafe-inline'; font-src 'self' data:; connect-src 'self'; script-src 'self'; "
            "frame-ancestors 'none'",
        )
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, exc: RequestValidationError):
    problems = []
    for err in exc.errors():
        where = ".".join(str(p) for p in err.get("loc", []) if p != "body")
        problems.append(f"{where}: {err.get('msg', 'invalid')}" if where else err.get("msg", "invalid"))
    return JSONResponse(status_code=422, content={"detail": {"message": "; ".join(problems)[:500]}})


if STATIC_DIR.is_dir() and (STATIC_DIR / "index.html").is_file():

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(404, detail={"message": "Not found"})
        candidate = (STATIC_DIR / full_path).resolve()
        if full_path and candidate.is_file() and STATIC_DIR.resolve() in candidate.parents:
            cache = "public, max-age=31536000, immutable" if "/assets/" in f"/{full_path}" else "no-cache"
            return FileResponse(candidate, headers={"Cache-Control": cache})
        return FileResponse(STATIC_DIR / "index.html", headers={"Cache-Control": "no-cache"})

else:

    @app.get("/", include_in_schema=False)
    async def no_frontend():
        return {"message": "Naap API is running. The web app is not built in this environment; "
                           "use `docker compose up` or run the Vite dev server in /frontend."}
