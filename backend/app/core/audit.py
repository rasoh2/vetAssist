"""Helper de auditoría inmutable (solo INSERT sobre tabla `auditoria`)."""

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.db.models import Auditoria


def registrar_auditoria(
    db: Session,
    *,
    usuario_id: uuid.UUID | None,
    accion: str,
    entidad: str,
    detalle: dict[str, Any] | None = None,
) -> None:
    """Inserta un evento de auditoría sin incluir secretos ni PII del tutor."""
    evento = Auditoria(
        usuario_id=usuario_id,
        accion=accion,
        entidad=entidad,
        detalle=detalle or {},
    )
    db.add(evento)
