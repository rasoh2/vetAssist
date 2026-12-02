"""Router de sugerencias diagnósticas deterministas (`P06`)."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import AuthenticatedUser, require_role, verify_csrf
from app.db.models import Caso, Enfermedad, Sugerencia
from app.db.session import get_db
from app.domain.motor_reglas import calcular_ranking_determinista
from app.schemas.fichas import SugerenciaResponse

router = APIRouter(
    prefix="/casos",
    tags=["sugerencias"],
    dependencies=[Depends(verify_csrf)],
)


def _get_owned_case(db: Session, caso_id: uuid.UUID, user_id: uuid.UUID) -> Caso:
    caso = db.scalar(select(Caso).where(Caso.id == caso_id, Caso.usuario_id == user_id))
    if caso is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Caso clínico no encontrado.",
        )
    return caso


@router.post("/{caso_id}/sugerencias", response_model=list[SugerenciaResponse])
def generar_sugerencias(
    caso_id: uuid.UUID,
    user: AuthenticatedUser = Depends(require_role("usuario_salud")),
    db: Session = Depends(get_db),
) -> list[SugerenciaResponse]:
    """Ejecuta `MotorReglas` determinista (cero LLM) sobre signos confirmados del caso."""
    caso = _get_owned_case(db, caso_id, user.id)
    results = calcular_ranking_determinista(db, caso)
    return [
        SugerenciaResponse(
            posicion=r["posicion"],
            enfermedad_id=r["enfermedad_id"],
            enfermedad_codigo=r["enfermedad_codigo"],
            enfermedad_nombre=r["enfermedad_nombre"],
            es_emergencia=r["es_emergencia"],
            ficha_id=r["ficha_id"],
            puntaje=r["puntaje"],
            explicacion=r["explicacion"],
            citas=r["citas"],
        )
        for r in results
    ]


@router.get("/{caso_id}/sugerencias", response_model=list[SugerenciaResponse])
def listar_sugerencias(
    caso_id: uuid.UUID,
    user: AuthenticatedUser = Depends(require_role("usuario_salud")),
    db: Session = Depends(get_db),
) -> list[SugerenciaResponse]:
    caso = _get_owned_case(db, caso_id, user.id)
    rows = db.execute(
        select(Sugerencia, Enfermedad)
        .join(Enfermedad, Sugerencia.enfermedad_id == Enfermedad.id)
        .where(Sugerencia.caso_id == caso.id)
        .order_by(Sugerencia.posicion.asc())
    ).all()
    return [
        SugerenciaResponse(
            posicion=sug.posicion,
            enfermedad_id=enf.id,
            enfermedad_codigo=enf.codigo,
            enfermedad_nombre=enf.nombre,
            es_emergencia=enf.es_emergencia,
            ficha_id=sug.ficha_id,
            puntaje=sug.puntaje,
            explicacion=sug.explicacion,
            citas=sug.citas,
        )
        for sug, enf in rows
    ]
