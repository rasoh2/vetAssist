"""Semilla idempotente de las 2 cuentas iniciales MVP (1 admin + 1 cuenta demo, sin SMTP).

Ejecutar desde backend/:
    python -m app.db.seed
"""

from sqlalchemy import text

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal


def seed_initial_users() -> None:
    if len(settings.seed_admin_password) < 12 or len(settings.seed_demo_password) < 12:
        raise ValueError(
            "SEED_ADMIN_PASSWORD y SEED_DEMO_PASSWORD deben definirse en .env con >= 12 caracteres."
        )

    admin_hash = hash_password(settings.seed_admin_password)
    demo_hash = hash_password(settings.seed_demo_password)

    with SessionLocal() as db:
        db.execute(
            text(
                """
                INSERT INTO usuarios (email, nombre, password_hash, rol_id, perfil_clinico, activo)
                VALUES (:email, :nombre, :pwd_hash, 2, NULL, true)
                ON CONFLICT (email) DO NOTHING
                """
            ),
            {
                "email": settings.seed_admin_email.lower().strip(),
                "nombre": settings.seed_admin_name,
                "pwd_hash": admin_hash,
            },
        )
        db.execute(
            text(
                """
                INSERT INTO usuarios (email, nombre, password_hash, rol_id, perfil_clinico, activo)
                VALUES (:email, :nombre, :pwd_hash, 1, :perfil, true)
                ON CONFLICT (email) DO NOTHING
                """
            ),
            {
                "email": settings.seed_demo_email.lower().strip(),
                "nombre": settings.seed_demo_name,
                "pwd_hash": demo_hash,
                "perfil": settings.seed_demo_perfil,
            },
        )
        db.commit()
    print("SEED_OK: 2 cuentas iniciales MVP verificadas (admin + cuenta demo usuario_salud).")


if __name__ == "__main__":
    seed_initial_users()
