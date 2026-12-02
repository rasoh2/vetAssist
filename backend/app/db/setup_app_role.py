"""Provisionamiento del rol aplicativo vetassist_app con REVOKE real en auditoria (SEC-009).

Ejecutar con credenciales de superusuario (DATABASE_MIGRATION_URL) tras `alembic upgrade head`:
    python -m app.db.setup_app_role
"""

import re

from sqlalchemy import create_engine, text

from app.core.config import settings

SAFE_IDENT_RE = re.compile(r"^[a-z_][a-z0-9_]{2,31}$")


def setup_app_role() -> None:
    role_name = settings.postgres_app_user
    role_pwd = settings.postgres_app_password
    if not SAFE_IDENT_RE.match(role_name):
        raise ValueError(f"Nombre de rol inválido: {role_name!r}")
    if len(role_pwd) < 12:
        raise ValueError("POSTGRES_APP_PASSWORD debe definirse en .env con >= 12 caracteres.")

    mig_url = settings.database_migration_url or settings.database_url
    eng = create_engine(mig_url, future=True)

    with eng.begin() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_roles WHERE rolname = :r"), {"r": role_name}
        ).scalar()
        escaped_pwd = role_pwd.replace("'", "''")
        if not exists:
            conn.execute(text(f"CREATE ROLE {role_name} LOGIN PASSWORD '{escaped_pwd}'"))
        else:
            conn.execute(text(f"ALTER ROLE {role_name} WITH LOGIN PASSWORD '{escaped_pwd}'"))

        conn.execute(text(f"GRANT USAGE ON SCHEMA public TO {role_name}"))
        conn.execute(
            text(
                f"GRANT SELECT, INSERT, UPDATE, DELETE "
                f"ON ALL TABLES IN SCHEMA public TO {role_name}"
            )
        )
        conn.execute(text(f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {role_name}"))
        # Inmutabilidad SEC-009: solo lectura e inserción sobre auditoria
        conn.execute(text(f"REVOKE UPDATE, DELETE, TRUNCATE ON auditoria FROM {role_name}"))

    print(
        f"APP_ROLE_OK: rol {role_name} configurado con REVOKE en auditoria."
    )


if __name__ == "__main__":
    setup_app_role()
