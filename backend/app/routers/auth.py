"""Router de autenticación: login, refresh, logout, cambio de clave y perfil."""

from datetime import UTC, datetime, timedelta

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import registrar_auditoria
from app.core.config import settings
from app.core.deps import (
    ACCESS_COOKIE,
    CSRF_COOKIE,
    REFRESH_COOKIE,
    AuthenticatedUser,
    get_current_user,
    verify_csrf,
)
from app.core.rate_limit import limiter
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_jwt_token,
    generate_csrf_token,
    hash_password,
    verify_password,
)
from app.db.models import Role, Usuario
from app.db.session import get_db
from app.schemas.auth import ChangePasswordRequest, LoginRequest, UserProfileResponse

router = APIRouter(prefix="/auth", tags=["auth"])

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15
_DUMMY_HASH = hash_password("DummyVetAssistConstantTime#2026")


def _set_auth_cookies(
    response: Response,
    *,
    usuario: Usuario,
    rol_nombre: str,
) -> None:
    access_token = create_access_token(
        user_id=str(usuario.id),
        role=rol_nombre,
        perfil_clinico=usuario.perfil_clinico,
        token_version=usuario.token_version,
        debe_cambiar_clave=usuario.debe_cambiar_clave,
    )
    refresh_token = create_refresh_token(
        user_id=str(usuario.id),
        token_version=usuario.token_version,
    )
    csrf_token = generate_csrf_token()

    response.set_cookie(
        key=ACCESS_COOKIE,
        value=access_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        max_age=settings.jwt_access_expire_minutes * 60,
        path="/",
    )
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=refresh_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        max_age=settings.jwt_refresh_expire_hours * 3600,
        path="/api/v1/auth",
    )
    response.set_cookie(
        key=CSRF_COOKIE,
        value=csrf_token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="strict",
        max_age=settings.jwt_refresh_expire_hours * 3600,
        path="/",
    )


def _clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(ACCESS_COOKIE, path="/")
    response.delete_cookie(REFRESH_COOKIE, path="/api/v1/auth")
    response.delete_cookie(CSRF_COOKIE, path="/")


@router.post("/login", response_model=UserProfileResponse)
@limiter.limit("10/minute")
def login(
    request: Request,
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> UserProfileResponse:
    row = db.execute(
        select(Usuario, Role.nombre)
        .join(Role, Usuario.rol_id == Role.id)
        .where(Usuario.email == payload.email)
    ).first()

    if row is None:
        verify_password(payload.password, _DUMMY_HASH)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas.",
        )

    usuario, rol_nombre = row
    now = datetime.now(UTC)

    if not usuario.activo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cuenta deshabilitada por administración.",
        )

    if usuario.bloqueada:
        if usuario.bloqueado_hasta and usuario.bloqueado_hasta > now:
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail=(
                    "Cuenta bloqueada por múltiples intentos fallidos. "
                    "Contacte al administrador."
                ),
            )
        if usuario.bloqueado_hasta is None:
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail="Cuenta bloqueada. Contacte al administrador para desbloquearla.",
            )
        usuario.bloqueada = False
        usuario.bloqueado_hasta = None
        usuario.intentos_fallidos = 0

    if not verify_password(payload.password, usuario.password_hash):
        usuario.intentos_fallidos += 1
        if usuario.intentos_fallidos >= MAX_FAILED_ATTEMPTS:
            usuario.bloqueada = True
            usuario.bloqueado_hasta = now + timedelta(minutes=LOCKOUT_MINUTES)
            registrar_auditoria(
                db,
                usuario_id=usuario.id,
                accion="LOGIN_LOCKED",
                entidad="usuarios",
                detalle={"intentos": usuario.intentos_fallidos},
            )
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail=(
                    "Cuenta bloqueada tras 5 intentos fallidos. "
                    "Contacte al administrador para desbloquearla."
                ),
            )
        registrar_auditoria(
            db,
            usuario_id=usuario.id,
            accion="LOGIN_FAILED",
            entidad="usuarios",
            detalle={"intentos": usuario.intentos_fallidos},
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas.",
        )

    if (
        usuario.debe_cambiar_clave
        and usuario.clave_temporal_expira_en is not None
        and usuario.clave_temporal_expira_en < now
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="La clave temporal expiró (24 h). Solicite restablecimiento al administrador.",
        )

    usuario.intentos_fallidos = 0
    usuario.bloqueada = False
    usuario.bloqueado_hasta = None
    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="LOGIN_OK",
        entidad="usuarios",
        detalle={"rol": rol_nombre},
    )
    db.commit()

    _set_auth_cookies(response, usuario=usuario, rol_nombre=rol_nombre)
    return UserProfileResponse(
        id=usuario.id,
        email=usuario.email,
        nombre=usuario.nombre,
        rol=rol_nombre,
        perfil_clinico=usuario.perfil_clinico,
        debe_cambiar_clave=usuario.debe_cambiar_clave,
    )


@router.post("/refresh", response_model=UserProfileResponse, dependencies=[Depends(verify_csrf)])
def refresh_session(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> UserProfileResponse:
    token = request.cookies.get(REFRESH_COOKIE)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token ausente.",
        )
    try:
        payload = decode_jwt_token(token)
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token inválido o expirado.",
        ) from exc

    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tipo de token inválido.",
        )

    row = db.execute(
        select(Usuario, Role.nombre)
        .join(Role, Usuario.rol_id == Role.id)
        .where(Usuario.id == payload.get("sub"))
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado.",
        )

    usuario, rol_nombre = row
    if not usuario.activo or usuario.bloqueada or payload.get("tv") != usuario.token_version:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sesión revocada.")

    _set_auth_cookies(response, usuario=usuario, rol_nombre=rol_nombre)
    return UserProfileResponse(
        id=usuario.id,
        email=usuario.email,
        nombre=usuario.nombre,
        rol=rol_nombre,
        perfil_clinico=usuario.perfil_clinico,
        debe_cambiar_clave=usuario.debe_cambiar_clave,
    )


@router.post("/logout", dependencies=[Depends(verify_csrf)])
def logout(
    response: Response,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    usuario = db.get(Usuario, current_user.id)
    if usuario is not None:
        usuario.token_version += 1
        registrar_auditoria(
            db,
            usuario_id=usuario.id,
            accion="LOGOUT",
            entidad="usuarios",
            detalle={},
        )
        db.commit()
    _clear_auth_cookies(response)
    return {"detail": "Sesión cerrada correctamente."}


@router.post(
    "/cambiar-clave",
    response_model=UserProfileResponse,
    dependencies=[Depends(verify_csrf)],
)
def change_password(
    payload: ChangePasswordRequest,
    response: Response,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserProfileResponse:
    if payload.current_password == payload.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La nueva contraseña debe ser distinta a la actual.",
        )

    row = db.execute(
        select(Usuario, Role.nombre)
        .join(Role, Usuario.rol_id == Role.id)
        .where(Usuario.id == current_user.id)
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado.",
        )

    usuario, rol_nombre = row
    if not verify_password(payload.current_password, usuario.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La contraseña actual es incorrecta.",
        )

    usuario.password_hash = hash_password(payload.new_password)
    usuario.debe_cambiar_clave = False
    usuario.clave_temporal_expira_en = None
    usuario.token_version += 1
    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="PASSWORD_CHANGED",
        entidad="usuarios",
        detalle={},
    )
    db.commit()

    _set_auth_cookies(response, usuario=usuario, rol_nombre=rol_nombre)
    return UserProfileResponse(
        id=usuario.id,
        email=usuario.email,
        nombre=usuario.nombre,
        rol=rol_nombre,
        perfil_clinico=usuario.perfil_clinico,
        debe_cambiar_clave=False,
    )


@router.get("/me", response_model=UserProfileResponse)
def me(current_user: AuthenticatedUser = Depends(get_current_user)) -> UserProfileResponse:
    return UserProfileResponse(
        id=current_user.id,
        email=current_user.email,
        nombre=current_user.nombre,
        rol=current_user.rol,
        perfil_clinico=current_user.perfil_clinico,
        debe_cambiar_clave=current_user.debe_cambiar_clave,
    )
