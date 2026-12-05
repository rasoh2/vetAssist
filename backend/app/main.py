import logging
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.config import PROJECT_ROOT, settings
from app.core.rate_limit import limiter
from app.routers.admin_catalogos import router as admin_catalogos_router
from app.routers.admin_fichas import router as admin_fichas_router
from app.routers.admin_usuarios import router as admin_usuarios_router
from app.routers.auth import router as auth_router
from app.routers.casos import router as casos_router
from app.routers.dosis_rag import router as dosis_rag_router
from app.routers.fichas import router as fichas_router
from app.routers.health import router as health_router
from app.routers.pacientes import router as pacientes_router
from app.routers.sugerencias import router as sugerencias_router

logger = logging.getLogger("vetassist")

app = FastAPI(
    title="VetAssist API",
    version="0.1.0",
    description="API de apoyo a la decisión clínica veterinaria felina (prototipo académico).",
    docs_url="/api/v1/docs" if settings.app_env != "production" else None,
    redoc_url=None,
)

app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return _rate_limit_exceeded_handler(request, exc)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-CSRF-Token"],
)


@app.middleware("http")
async def attach_request_id_and_security_headers(request: Request, call_next):
    req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.request_id = req_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = req_id
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if settings.cookie_secure:
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
        )
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    req_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    logger.exception("Unhandled error request_id=%s path=%s", req_id, request.url.path)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Error interno del servidor. Intente nuevamente.",
            "request_id": req_id,
        },
    )


app.include_router(health_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(admin_usuarios_router, prefix="/api/v1")
app.include_router(admin_fichas_router, prefix="/api/v1")
app.include_router(admin_catalogos_router, prefix="/api/v1")
app.include_router(pacientes_router, prefix="/api/v1")
app.include_router(casos_router, prefix="/api/v1")
app.include_router(fichas_router, prefix="/api/v1")
app.include_router(sugerencias_router, prefix="/api/v1")
app.include_router(dosis_rag_router, prefix="/api/v1")


def _resolve_static_dir() -> Path | None:
    candidates: list[Path] = []
    if settings.frontend_dist_dir.strip():
        candidates.append(Path(settings.frontend_dist_dir.strip()))
    candidates.extend([Path("/app/static"), PROJECT_ROOT / "frontend" / "dist"])
    for cand in candidates:
        if (cand / "index.html").is_file():
            return cand.resolve()
    return None


_STATIC_DIR = _resolve_static_dir()
if _STATIC_DIR is not None:
    _static_root: Path = _STATIC_DIR
    _assets_dir = _static_root / "assets"
    if _assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(_assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Endpoint no encontrado.")
        target = (_static_root / full_path).resolve()
        if full_path and target.is_file() and _static_root in target.parents:
            return FileResponse(target)
        return FileResponse(_static_root / "index.html")
