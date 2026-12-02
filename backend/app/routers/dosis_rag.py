"""Router de medicamentos, Calculadora de Dosis Decimal (`P07`) y Chat RAG (`P07`)."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.servicio_rag import consultar_rag
from app.core.deps import AuthenticatedUser, require_role, verify_csrf
from app.db.models import Caso, ChatMensaje, DosisReferencia, Medicamento
from app.db.session import get_db
from app.domain.calculadora_dosis import calcular_dosis_decimal
from app.schemas.dosis_rag import (
    CalculoDosisRequest,
    CalculoDosisResponse,
    ChatMensajeResponse,
    ChatPreguntaRequest,
    DosisRefItem,
    MedicamentoItem,
)

router = APIRouter(tags=["dosis-rag"], dependencies=[Depends(verify_csrf)])


def _get_owned_case(db: Session, caso_id: uuid.UUID, user_id: uuid.UUID) -> Caso:
    caso = db.scalar(select(Caso).where(Caso.id == caso_id, Caso.usuario_id == user_id))
    if caso is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Caso clínico no encontrado.",
        )
    return caso


@router.get("/medicamentos", response_model=list[MedicamentoItem])
def list_medicamentos(
    _user: AuthenticatedUser = Depends(require_role("usuario_salud", "administrador")),
    db: Session = Depends(get_db),
) -> list[MedicamentoItem]:
    meds = db.scalars(select(Medicamento).order_by(Medicamento.nombre_comercial)).all()
    refs = db.scalars(select(DosisReferencia).order_by(DosisReferencia.id)).all()
    refs_by_med: dict[int, list[DosisRefItem]] = {}
    for r in refs:
        refs_by_med.setdefault(r.medicamento_id, []).append(
            DosisRefItem(
                id=r.id,
                via=r.via,
                dosis_min=r.dosis_min,
                dosis_max=r.dosis_max,
                unidad=r.unidad,
            )
        )
    return [
        MedicamentoItem(
            id=m.id,
            nombre_comercial=m.nombre_comercial,
            principio_activo=m.principio_activo,
            registro_sag=m.registro_sag,
            concentracion_mg_ml=m.concentracion_mg_ml,
            condicion_venta=m.condicion_venta,
            activo=m.activo,
            dosis_referencia=refs_by_med.get(m.id, []),
        )
        for m in meds
    ]


@router.post("/dosis/calcular", response_model=CalculoDosisResponse)
def calcular_dosis(
    payload: CalculoDosisRequest,
    user: AuthenticatedUser = Depends(require_role("usuario_salud")),
    db: Session = Depends(get_db),
) -> CalculoDosisResponse:
    caso = _get_owned_case(db, payload.caso_id, user.id)
    res = calcular_dosis_decimal(
        db,
        caso=caso,
        dosis_referencia_id=payload.dosis_referencia_id,
        peso_kg=payload.peso_kg,
    )
    return CalculoDosisResponse(**res)


@router.get("/casos/{caso_id}/chat", response_model=list[ChatMensajeResponse])
def get_chat_caso(
    caso_id: uuid.UUID,
    user: AuthenticatedUser = Depends(require_role("usuario_salud")),
    db: Session = Depends(get_db),
) -> list[ChatMensajeResponse]:
    caso = _get_owned_case(db, caso_id, user.id)
    msgs = db.scalars(
        select(ChatMensaje)
        .where(ChatMensaje.caso_id == caso.id)
        .order_by(ChatMensaje.id.asc())
    ).all()
    return [
        ChatMensajeResponse(
            id=m.id,
            autor=m.autor,
            contenido=m.contenido,
            citas=m.citas,
            sin_respaldo=m.sin_respaldo,
            creado_en=m.creado_en,
        )
        for m in msgs
    ]


@router.post("/casos/{caso_id}/chat", response_model=ChatMensajeResponse)
def post_chat_caso(
    caso_id: uuid.UUID,
    payload: ChatPreguntaRequest,
    user: AuthenticatedUser = Depends(require_role("usuario_salud")),
    db: Session = Depends(get_db),
) -> ChatMensajeResponse:
    caso = _get_owned_case(db, caso_id, user.id)
    res = consultar_rag(db, caso, payload.pregunta)
    return ChatMensajeResponse(**res)
