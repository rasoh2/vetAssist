from fastapi import APIRouter
from sqlalchemy import text

from app.core.config import settings
from app.db.session import engine

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict[str, object]:
    db_ok = False
    ext_vector = False
    ext_pgcrypto = False
    tables_count = 0

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            db_ok = True
            exts = {
                row[0]
                for row in conn.execute(
                    text("SELECT extname FROM pg_extension WHERE extname IN ('vector', 'pgcrypto')")
                ).fetchall()
            }
            ext_vector = "vector" in exts
            ext_pgcrypto = "pgcrypto" in exts
            tables_count = int(
                conn.execute(
                    text(
                        "SELECT count(*) FROM information_schema.tables "
                        "WHERE table_schema = 'public' AND table_type = 'BASE TABLE' "
                        "AND table_name <> 'alembic_version'"
                    )
                ).scalar()
                or 0
            )
    except Exception:
        db_ok = False

    status = "ok" if (db_ok and ext_vector and ext_pgcrypto and tables_count == 18) else "degraded"
    return {
        "status": status,
        "service": "vetassist-backend",
        "ai_provider_mode": settings.ai_provider_mode,
        "database": {
            "connected": db_ok,
            "pgvector": ext_vector,
            "pgcrypto": ext_pgcrypto,
            "tables": tables_count,
        },
    }
