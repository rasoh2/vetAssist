"""Router administrativo de usuarios (`P08`, solo `administrador`)."""

import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import registrar_auditoria
from app.core.deps import AuthenticatedUser, require_role, verify_csrf
from app.core.security import generate_temporary_password, hash_password
from app.db.models import Role, Usuario
from app.db.session import get_db
from app.schemas.admin import (
    AdminUserCreate,
    AdminUserItem,
    AdminUserUpdate,
    AdminUserWithTempPassword,
)

router = APIRouter(
    prefix="/admin/usuarios",
    tags=["admin-usuarios"],
    dependencies=[Depends(verify_csrf)],
)

TEMP_PASSWORD_HOURS = 24


def _to_item(usuario: Usuario, rol_nombre: str) -> AdminUserItem:
    return AdminUserItem(
        id=usuario.id,
        email=usuario.email,
        nombre=usuario.nombre,
        rol=rol_nombre,
        perfil_clinico=usuario.perfil_clinico,
        activo=usuario.activo,
        debe_cambiar_clave=usuario.debe_cambiar_clave,
        bloqueada=usuario.bloqueada,
        intentos_fallidos=usuario.intentos_fallidos,
        creado_en=usuario.creado_en,
    )


@router.get("", response_model=list[AdminUserItem])
def list_users(
    _admin: AuthenticatedUser = Depends(require_role("administrador")),
    db: Session = Depends(get_db),
) -> list[AdminUserItem]:
    rows = db.execute(
        select(Usuario, Role.nombre)
        .join(Role, Usuario.rol_id == Role.id)
        .order_by(Usuario.creado_en.desc())
    ).all()
    return [_to_item(u, r) for u, r in rows]


@router.post("", response_model=AdminUserWithTempPassword, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: AdminUserCreate,
    admin: AuthenticatedUser = Depends(require_role("administrador")),
    db: Session = Depends(get_db),
) -> AdminUserWithTempPassword:
    existing = db.scalar(select(Usuario).where(Usuario.email == payload.email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe un usuario registrado con ese correo.",
        )

    role_row = db.scalar(select(Role).where(Role.nombre == payload.rol))
    if role_row is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Rol inválido.")

    temp_pwd = generate_temporary_password(16)
    expira_en = datetime.now(UTC) + timedelta(hours=TEMP_PASSWORD_HOURS)

    nuevo = Usuario(
        email=payload.email,
        nombre=payload.nombre.strip(),
        password_hash=hash_password(temp_pwd),
        rol_id=role_row.id,
        perfil_clinico=payload.perfil_clinico,
        activo=True,
        debe_cambiar_clave=True,
        clave_temporal_expira_en=expira_en,
        creado_por=admin.id,
    )
    db.add(nuevo)
    db.flush()
    registrar_auditoria(
        db,
        usuario_id=admin.id,
        accion="ADMIN_USER_CREATED",
        entidad="usuarios",
        detalle={"target_user_id": str(nuevo.id), "rol": payload.rol},
    )
    db.commit()
    db.refresh(nuevo)

    return AdminUserWithTempPassword(
        usuario=_to_item(nuevo, role_row.nombre),
        clave_temporal=temp_pwd,
        expira_en=expira_en,
    )


@router.patch("/{user_id}", response_model=AdminUserItem)
def update_user(
    user_id: uuid.UUID,
    payload: AdminUserUpdate,
    admin: AuthenticatedUser = Depends(require_role("administrador")),
    db: Session = Depends(get_db),
) -> AdminUserItem:
    row = db.execute(
        select(Usuario, Role.nombre)
        .join(Role, Usuario.rol_id == Role.id)
        .where(Usuario.id == user_id)
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado.")

    usuario, rol_nombre = row
    if payload.activo is False and usuario.id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puede deshabilitar su propia cuenta activa.",
        )

    if payload.nombre is not None:
        usuario.nombre = payload.nombre.strip()
    if payload.activo is not None:
        usuario.activo = payload.activo
        if not payload.activo:
            usuario.token_version += 1
    if payload.perfil_clinico is not None:
        if rol_nombre != "usuario_salud":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Solo usuario_salud admite perfil_clinico.",
            )
        usuario.perfil_clinico = payload.perfil_clinico

    registrar_auditoria(
        db,
        usuario_id=admin.id,
        accion="ADMIN_USER_UPDATED",
        entidad="usuarios",
        detalle={"target_user_id": str(usuario.id), "activo": usuario.activo},
    )
    db.commit()
    db.refresh(usuario)
    return _to_item(usuario, rol_nombre)


@router.post("/{user_id}/desbloquear", response_model=AdminUserItem)
def unlock_user(
    user_id: uuid.UUID,
    admin: AuthenticatedUser = Depends(require_role("administrador")),
    db: Session = Depends(get_db),
) -> AdminUserItem:
    row = db.execute(
        select(Usuario, Role.nombre)
        .join(Role, Usuario.rol_id == Role.id)
        .where(Usuario.id == user_id)
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado.")

    usuario, rol_nombre = row
    usuario.bloqueada = False
    usuario.bloqueado_hasta = None
    usuario.intentos_fallidos = 0
    registrar_auditoria(
        db,
        usuario_id=admin.id,
        accion="ADMIN_USER_UNLOCKED",
        entidad="usuarios",
        detalle={"target_user_id": str(usuario.id)},
    )
    db.commit()
    db.refresh(usuario)
    return _to_item(usuario, rol_nombre)


@router.post("/{user_id}/restablecer-clave", response_model=AdminUserWithTempPassword)
def reset_user_password(
    user_id: uuid.UUID,
    admin: AuthenticatedUser = Depends(require_role("administrador")),
    db: Session = Depends(get_db),
) -> AdminUserWithTempPassword:
    row = db.execute(
        select(Usuario, Role.nombre)
        .join(Role, Usuario.rol_id == Role.id)
        .where(Usuario.id == user_id)
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado.")

    usuario, rol_nombre = row
    temp_pwd = generate_temporary_password(16)
    expira_en = datetime.now(UTC) + timedelta(hours=TEMP_PASSWORD_HOURS)

    usuario.password_hash = hash_password(temp_pwd)
    usuario.debe_cambiar_clave = True
    usuario.clave_temporal_expira_en = expira_en
    usuario.bloqueada = False
    usuario.bloqueado_hasta = None
    usuario.intentos_fallidos = 0
    usuario.token_version += 1

    registrar_auditoria(
        db,
        usuario_id=admin.id,
        accion="ADMIN_PASSWORD_RESET",
        entidad="usuarios",
        detalle={"target_user_id": str(usuario.id)},
    )
    db.commit()
    db.refresh(usuario)

    return AdminUserWithTempPassword(
        usuario=_to_item(usuario, rol_nombre),
        clave_temporal=temp_pwd,
        expira_en=expira_en,
    )
