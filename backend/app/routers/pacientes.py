"""Router de pacientes felinos con cifrado AES-256 (`pgcrypto`) y anti-IDOR."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.audit import registrar_auditoria
from app.core.config import settings
from app.core.deps import AuthenticatedUser, require_role, verify_csrf
from app.db.session import get_db
from app.schemas.clinica import PacienteCreate, PacienteResponse, PacienteUpdate

router = APIRouter(
    prefix="/pacientes",
    tags=["pacientes"],
    dependencies=[Depends(verify_csrf)],
)


def _fetch_owned_patient(
    db: Session,
    paciente_id: uuid.UUID,
    owner_id: uuid.UUID,
) -> PacienteResponse:
    row = db.execute(
        text(
            """
            SELECT id, nombre, sexo, fecha_nacimiento_aprox, esterilizado,
                   tutor_nombre,
                   pgp_sym_decrypt(tutor_contacto_cifrado, :key) AS tutor_contacto,
                   creado_en
            FROM pacientes
            WHERE id = :pid AND creado_por = :uid
            """
        ),
        {"pid": str(paciente_id), "uid": str(owner_id), "key": settings.pgcrypto_key},
    ).mappings().first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Paciente no encontrado.",
        )
    return PacienteResponse(**row)


@router.get("", response_model=list[PacienteResponse])
def list_pacientes(
    user: AuthenticatedUser = Depends(require_role("usuario_salud")),
    db: Session = Depends(get_db),
) -> list[PacienteResponse]:
    rows = db.execute(
        text(
            """
            SELECT id, nombre, sexo, fecha_nacimiento_aprox, esterilizado,
                   tutor_nombre,
                   pgp_sym_decrypt(tutor_contacto_cifrado, :key) AS tutor_contacto,
                   creado_en
            FROM pacientes
            WHERE creado_por = :uid
            ORDER BY creado_en DESC
            """
        ),
        {"uid": str(user.id), "key": settings.pgcrypto_key},
    ).mappings().all()
    return [PacienteResponse(**r) for r in rows]


@router.post("", response_model=PacienteResponse, status_code=status.HTTP_201_CREATED)
def create_paciente(
    payload: PacienteCreate,
    user: AuthenticatedUser = Depends(require_role("usuario_salud")),
    db: Session = Depends(get_db),
) -> PacienteResponse:
    row = db.execute(
        text(
            """
            INSERT INTO pacientes (
                nombre, sexo, fecha_nacimiento_aprox, esterilizado,
                tutor_nombre, tutor_contacto_cifrado, creado_por
            )
            VALUES (
                :nombre, :sexo, :fecha_nac, :esterilizado,
                :tutor_nombre,
                pgp_sym_encrypt(:tutor_contacto, :key, 'cipher-algo=aes256'),
                :creado_por
            )
            RETURNING id
            """
        ),
        {
            "nombre": payload.nombre.strip(),
            "sexo": payload.sexo,
            "fecha_nac": payload.fecha_nacimiento_aprox,
            "esterilizado": payload.esterilizado,
            "tutor_nombre": payload.tutor_nombre.strip(),
            "tutor_contacto": payload.tutor_contacto.strip(),
            "key": settings.pgcrypto_key,
            "creado_por": str(user.id),
        },
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No se pudo registrar el paciente.",
        )
    paciente_id = row[0]
    registrar_auditoria(
        db,
        usuario_id=user.id,
        accion="PACIENTE_CREATED",
        entidad="pacientes",
        detalle={"paciente_id": str(paciente_id)},
    )
    db.commit()
    return _fetch_owned_patient(db, paciente_id, user.id)


@router.get("/{paciente_id}", response_model=PacienteResponse)
def get_paciente(
    paciente_id: uuid.UUID,
    user: AuthenticatedUser = Depends(require_role("usuario_salud")),
    db: Session = Depends(get_db),
) -> PacienteResponse:
    return _fetch_owned_patient(db, paciente_id, user.id)


@router.patch("/{paciente_id}", response_model=PacienteResponse)
def update_paciente(
    paciente_id: uuid.UUID,
    payload: PacienteUpdate,
    user: AuthenticatedUser = Depends(require_role("usuario_salud")),
    db: Session = Depends(get_db),
) -> PacienteResponse:
    _ = _fetch_owned_patient(db, paciente_id, user.id)
    has_changes = any(
        val is not None
        for val in (
            payload.nombre,
            payload.sexo,
            payload.fecha_nacimiento_aprox,
            payload.esterilizado,
            payload.tutor_nombre,
            payload.tutor_contacto,
        )
    )
    if has_changes:
        db.execute(
            text(
                """
                UPDATE pacientes
                SET nombre = COALESCE(:nombre, nombre),
                    sexo = COALESCE(:sexo, sexo),
                    fecha_nacimiento_aprox = COALESCE(:fecha_nac, fecha_nacimiento_aprox),
                    esterilizado = COALESCE(:esterilizado, esterilizado),
                    tutor_nombre = COALESCE(:tutor_nombre, tutor_nombre),
                    tutor_contacto_cifrado = CASE
                        WHEN CAST(:tutor_contacto AS text) IS NOT NULL
                        THEN pgp_sym_encrypt(:tutor_contacto, :key, 'cipher-algo=aes256')
                        ELSE tutor_contacto_cifrado
                    END
                WHERE id = :pid AND creado_por = :uid
                """
            ),
            {
                "pid": str(paciente_id),
                "uid": str(user.id),
                "key": settings.pgcrypto_key,
                "nombre": payload.nombre.strip() if payload.nombre is not None else None,
                "sexo": payload.sexo,
                "fecha_nac": payload.fecha_nacimiento_aprox,
                "esterilizado": payload.esterilizado,
                "tutor_nombre": (
                    payload.tutor_nombre.strip() if payload.tutor_nombre is not None else None
                ),
                "tutor_contacto": (
                    payload.tutor_contacto.strip() if payload.tutor_contacto is not None else None
                ),
            },
        )
        registrar_auditoria(
            db,
            usuario_id=user.id,
            accion="PACIENTE_UPDATED",
            entidad="pacientes",
            detalle={"paciente_id": str(paciente_id)},
        )
        db.commit()

    return _fetch_owned_patient(db, paciente_id, user.id)
