"""CLI de recuperación local de cuenta administrador (sin SMTP).

Uso:
    python -m app.db.cli_recover_admin --email admin@vetassist.cl
"""

import argparse
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.core.audit import registrar_auditoria
from app.core.security import generate_temporary_password, hash_password
from app.db.models import Role, Usuario
from app.db.session import SessionLocal


def recover_admin(email: str) -> str:
    """Desbloquea un administrador y genera clave temporal única válida 24 h."""
    normalized = email.strip().lower()
    temp_pwd = generate_temporary_password(16)
    expira_en = datetime.now(UTC) + timedelta(hours=24)

    with SessionLocal() as db:
        row = db.execute(
            select(Usuario, Role.nombre)
            .join(Role, Usuario.rol_id == Role.id)
            .where(Usuario.email == normalized)
        ).first()
        if row is None:
            raise SystemExit(f"Usuario no encontrado: {normalized}")

        usuario, rol_nombre = row
        if rol_nombre != "administrador":
            raise SystemExit(f"El usuario {normalized} no tiene rol administrador.")

        usuario.password_hash = hash_password(temp_pwd)
        usuario.activo = True
        usuario.bloqueada = False
        usuario.bloqueado_hasta = None
        usuario.intentos_fallidos = 0
        usuario.debe_cambiar_clave = True
        usuario.clave_temporal_expira_en = expira_en
        usuario.token_version += 1

        registrar_auditoria(
            db,
            usuario_id=usuario.id,
            accion="CLI_ADMIN_RECOVERED",
            entidad="usuarios",
            detalle={"email": normalized},
        )
        db.commit()
    return temp_pwd


def main() -> None:
    parser = argparse.ArgumentParser(description="Recuperar cuenta administrador VetAssist.")
    parser.add_argument("--email", required=True, help="Correo del administrador")
    args = parser.parse_args()
    temp_pwd = recover_admin(args.email)
    print(f"ADMIN_RECOVERED_OK email={args.email.strip().lower()} temp_password={temp_pwd}")


if __name__ == "__main__":
    main()
