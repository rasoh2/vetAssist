"""Router de casos clínicos (Emergencia/Consulta), signos y extracción RF04."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.factory import get_ai_provider
from app.core.audit import registrar_auditoria
from app.core.deps import AuthenticatedUser, require_role, verify_csrf
from app.core.pii_filter import sanear_pii
from app.db.models import Caso, CasoSigno, Paciente, Signo
from app.db.session import get_db
from app.schemas.clinica import (
    CasoCreate,
    CasoResponse,
    CasoSignoInput,
    CasoSignoItem,
    CasoUpdate,
    ExtraccionSignosRequest,
    ExtraccionSignosResponse,
    SignoCatalogoItem,
    SignoExtraidoItem,
)

router = APIRouter(tags=["casos"], dependencies=[Depends(verify_csrf)])


def _get_owned_case(db: Session, caso_id: uuid.UUID, user_id: uuid.UUID) -> Caso:
    caso = db.scalar(
        select(Caso).where(Caso.id == caso_id, Caso.usuario_id == user_id)
    )
    if caso is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Caso clínico no encontrado.",
        )
    return caso


def _build_case_response(db: Session, caso: Caso) -> CasoResponse:
    rows = db.execute(
        select(CasoSigno, Signo)
        .join(Signo, CasoSigno.signo_id == Signo.id)
        .where(CasoSigno.caso_id == caso.id)
        .order_by(Signo.sistema, Signo.nombre)
    ).all()
    signos = [
        CasoSignoItem(
            signo_id=s.id,
            codigo=s.codigo,
            nombre=s.nombre,
            sistema=s.sistema,
            valor=cs.valor,
            origen=cs.origen,
        )
        for cs, s in rows
    ]
    return CasoResponse(
        id=caso.id,
        paciente_id=caso.paciente_id,
        tipo=caso.tipo,
        estado=caso.estado,
        peso_kg=caso.peso_kg,
        texto_libre=caso.texto_libre,
        anamnesis=caso.anamnesis,
        creado_en=caso.creado_en,
        signos=signos,
    )


@router.get("/signos", response_model=list[SignoCatalogoItem])
def list_signos(
    _user: AuthenticatedUser = Depends(require_role("usuario_salud", "administrador")),
    db: Session = Depends(get_db),
) -> list[SignoCatalogoItem]:
    rows = db.scalars(select(Signo).order_by(Signo.sistema, Signo.nombre)).all()
    return [
        SignoCatalogoItem(id=s.id, codigo=s.codigo, nombre=s.nombre, sistema=s.sistema)
        for s in rows
    ]


@router.get("/casos", response_model=list[CasoResponse])
def list_casos(
    user: AuthenticatedUser = Depends(require_role("usuario_salud")),
    db: Session = Depends(get_db),
) -> list[CasoResponse]:
    casos = db.scalars(
        select(Caso).where(Caso.usuario_id == user.id).order_by(Caso.creado_en.desc())
    ).all()
    return [_build_case_response(db, c) for c in casos]


@router.post("/casos", response_model=CasoResponse, status_code=status.HTTP_201_CREATED)
def create_caso(
    payload: CasoCreate,
    user: AuthenticatedUser = Depends(require_role("usuario_salud")),
    db: Session = Depends(get_db),
) -> CasoResponse:
    if payload.paciente_id is not None:
        paciente = db.scalar(
            select(Paciente).where(
                Paciente.id == payload.paciente_id,
                Paciente.creado_por == user.id,
            )
        )
        if paciente is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Paciente asociado no encontrado.",
            )

    caso = Caso(
        paciente_id=payload.paciente_id,
        usuario_id=user.id,
        tipo=payload.tipo,
        estado="abierto",
        peso_kg=payload.peso_kg,
        texto_libre=payload.texto_libre.strip() if payload.texto_libre else None,
        anamnesis=payload.anamnesis,
    )
    db.add(caso)
    db.flush()
    registrar_auditoria(
        db,
        usuario_id=user.id,
        accion="CASO_CREATED",
        entidad="casos",
        detalle={"caso_id": str(caso.id), "tipo": caso.tipo},
    )
    db.commit()
    db.refresh(caso)
    return _build_case_response(db, caso)


@router.get("/casos/{caso_id}", response_model=CasoResponse)
def get_caso(
    caso_id: uuid.UUID,
    user: AuthenticatedUser = Depends(require_role("usuario_salud")),
    db: Session = Depends(get_db),
) -> CasoResponse:
    caso = _get_owned_case(db, caso_id, user.id)
    return _build_case_response(db, caso)


@router.patch("/casos/{caso_id}", response_model=CasoResponse)
def update_caso(
    caso_id: uuid.UUID,
    payload: CasoUpdate,
    user: AuthenticatedUser = Depends(require_role("usuario_salud")),
    db: Session = Depends(get_db),
) -> CasoResponse:
    caso = _get_owned_case(db, caso_id, user.id)
    if payload.estado is not None:
        caso.estado = payload.estado
    if payload.peso_kg is not None:
        caso.peso_kg = payload.peso_kg
    if payload.texto_libre is not None:
        caso.texto_libre = payload.texto_libre.strip()
    if payload.anamnesis is not None:
        caso.anamnesis = payload.anamnesis

    registrar_auditoria(
        db,
        usuario_id=user.id,
        accion="CASO_UPDATED",
        entidad="casos",
        detalle={"caso_id": str(caso.id), "estado": caso.estado},
    )
    db.commit()
    db.refresh(caso)
    return _build_case_response(db, caso)


@router.post("/casos/{caso_id}/signos/extraer", response_model=ExtraccionSignosResponse)
def extraer_signos_asistido(
    caso_id: uuid.UUID,
    payload: ExtraccionSignosRequest,
    user: AuthenticatedUser = Depends(require_role("usuario_salud")),
    db: Session = Depends(get_db),
) -> ExtraccionSignosResponse:
    """Extrae signos tras sanear PII (`RNF03`). No persiste hasta confirmación (`RF04`)."""
    _ = _get_owned_case(db, caso_id, user.id)
    texto_saneado = sanear_pii(payload.texto_libre)
    signos_db = db.scalars(select(Signo).order_by(Signo.id)).all()
    catalogo = [
        {"id": s.id, "codigo": s.codigo, "nombre": s.nombre, "sistema": s.sistema}
        for s in signos_db
    ]
    provider = get_ai_provider()
    sugeridos_raw = provider.extraer_signos(texto_saneado, catalogo)
    return ExtraccionSignosResponse(
        texto_saneado=texto_saneado,
        signos_sugeridos=[SignoExtraidoItem(**item) for item in sugeridos_raw],
        requiere_confirmacion=True,
    )


@router.post("/casos/{caso_id}/signos", response_model=CasoResponse)
def confirmar_signos_caso(
    caso_id: uuid.UUID,
    items: list[CasoSignoInput],
    user: AuthenticatedUser = Depends(require_role("usuario_salud")),
    db: Session = Depends(get_db),
) -> CasoResponse:
    """Persiste signos confirmados por el profesional clínico (`guiado` o `ia_confirmado`)."""
    caso = _get_owned_case(db, caso_id, user.id)
    valid_ids = set(db.scalars(select(Signo.id)).all())

    for item in items:
        if item.signo_id not in valid_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Signo inválido: {item.signo_id}",
            )
        existing = db.get(CasoSigno, (caso.id, item.signo_id))
        if existing is None:
            db.add(
                CasoSigno(
                    caso_id=caso.id,
                    signo_id=item.signo_id,
                    valor=item.valor,
                    origen=item.origen,
                )
            )
        else:
            existing.valor = item.valor
            existing.origen = item.origen

    registrar_auditoria(
        db,
        usuario_id=user.id,
        accion="CASO_SIGNOS_CONFIRMED",
        entidad="caso_signos",
        detalle={"caso_id": str(caso.id), "cantidad": len(items)},
    )
    db.commit()
    return _build_case_response(db, caso)
