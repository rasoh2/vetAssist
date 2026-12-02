"""Dependencias de autenticación JWT en cookies HttpOnly, CSRF y RBAC."""

import secrets
import uuid
from dataclasses import dataclass

import jwt
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decode_jwt_token
from app.db.models import Role, Usuario
from app.db.session import get_db

ACCESS_COOKIE = "vetassist_access"
REFRESH_COOKIE = "vetassist_refresh"
CSRF_COOKIE = "vetassist_csrf"


@dataclass(frozen=True)
class AuthenticatedUser:
    """Representación del usuario autenticado extraída desde BD y JWT."""

    id: uuid.UUID
    email: str
    nombre: str
    rol: str
    perfil_clinico: str | None
    debe_cambiar_clave: bool
    token_version: int


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> AuthenticatedUser:
    """Valida cookie `vetassist_access`, vigencia en BD y `token_version`."""
    token = request.cookies.get(ACCESS_COOKIE)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesión no iniciada o expirada.",
        )

    try:
        payload = decode_jwt_token(token)
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de sesión inválido o expirado.",
        ) from exc

    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tipo de token inválido.",
        )

    try:
        user_id = uuid.UUID(str(payload.get("sub")))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Identificador de sesión inválido.",
        ) from exc

    row = db.execute(
        select(Usuario, Role.nombre)
        .join(Role, Usuario.rol_id == Role.id)
        .where(Usuario.id == user_id)
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado.",
        )

    usuario, rol_nombre = row
    if not usuario.activo or usuario.bloqueada:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Cuenta deshabilitada o bloqueada.",
        )
    if payload.get("tv") != usuario.token_version:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesión revocada. Inicie sesión nuevamente.",
        )

    return AuthenticatedUser(
        id=usuario.id,
        email=usuario.email,
        nombre=usuario.nombre,
        rol=rol_nombre,
        perfil_clinico=usuario.perfil_clinico,
        debe_cambiar_clave=usuario.debe_cambiar_clave,
        token_version=usuario.token_version,
    )


def verify_csrf(request: Request) -> None:
    """Exige coincidencia entre cookie `vetassist_csrf` y cabecera `X-CSRF-Token`."""
    if request.method.upper() in {"GET", "HEAD", "OPTIONS"}:
        return
    cookie_csrf = request.cookies.get(CSRF_COOKIE, "")
    header_csrf = request.headers.get("X-CSRF-Token", "")
    if not cookie_csrf or not header_csrf or not secrets.compare_digest(cookie_csrf, header_csrf):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Validación CSRF fallida.",
        )


def require_password_changed(
    user: AuthenticatedUser = Depends(get_current_user),
) -> AuthenticatedUser:
    """Bloquea acceso operativo si el usuario tiene cambio de clave pendiente (`P02`)."""
    if user.debe_cambiar_clave:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Debe cambiar su contraseña temporal antes de continuar.",
        )
    return user


def require_role(*allowed_roles: str):
    """Dependencia RBAC estricta por rol."""

    def _checker(user: AuthenticatedUser = Depends(require_password_changed)) -> AuthenticatedUser:
        if user.rol not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene permisos para acceder a este recurso.",
            )
        return user

    return _checker
