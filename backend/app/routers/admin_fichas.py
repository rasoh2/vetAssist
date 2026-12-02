"""Router administrativo de fichas clínicas, publicación e indexación `pgvector` (P09)."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.ai.factory import get_ai_provider
from app.core.audit import registrar_auditoria
from app.core.config import settings
from app.core.deps import AuthenticatedUser, require_role, verify_csrf
from app.db.models import Enfermedad, Ficha, FichaFragmento, Fuente
from app.db.session import get_db
from app.schemas.fichas import (
    EnfermedadItem,
    FichaCreate,
    FichaItem,
    FichaUpdate,
    FuenteItem,
)

router = APIRouter(
    prefix="/admin",
    tags=["admin-fichas"],
    dependencies=[Depends(verify_csrf)],
)


def chunk_clinical_text(contenido: str, max_chars: int = 550) -> list[str]:
    """Divide contenido clínico en fragmentos coherentes por párrafo/oración."""
    paragraphs = [p.strip() for p in contenido.split("\n") if p.strip()]
    chunks: list[str] = []
    buffer = ""
    for para in paragraphs:
        if len(buffer) + len(para) + 1 <= max_chars:
            buffer = f"{buffer} {para}".strip()
        else:
            if buffer:
                chunks.append(buffer)
            buffer = para[:max_chars]
    if buffer:
        chunks.append(buffer)
    return chunks or [contenido[:max_chars]]


def _to_item(ficha: Ficha, enf: Enfermedad, fuente: Fuente) -> FichaItem:
    return FichaItem(
        id=ficha.id,
        enfermedad_id=ficha.enfermedad_id,
        enfermedad_nombre=enf.nombre,
        version=ficha.version,
        contenido=ficha.contenido,
        fuente_id=ficha.fuente_id,
        fuente_titulo=fuente.titulo,
        pagina=ficha.pagina,
        estado=ficha.estado,
        redactor_id=ficha.redactor_id,
        revisor_id=ficha.revisor_id,
        creado_en=ficha.creado_en,
    )


@router.get("/enfermedades", response_model=list[EnfermedadItem])
def list_enfermedades(
    _admin: AuthenticatedUser = Depends(require_role("administrador")),
    db: Session = Depends(get_db),
) -> list[EnfermedadItem]:
    rows = db.scalars(select(Enfermedad).order_by(Enfermedad.nombre)).all()
    return [
        EnfermedadItem(id=e.id, codigo=e.codigo, nombre=e.nombre, es_emergencia=e.es_emergencia)
        for e in rows
    ]


@router.get("/fuentes", response_model=list[FuenteItem])
def list_fuentes(
    _admin: AuthenticatedUser = Depends(require_role("administrador")),
    db: Session = Depends(get_db),
) -> list[FuenteItem]:
    rows = db.scalars(select(Fuente).order_by(Fuente.id)).all()
    return [
        FuenteItem(id=f.id, titulo=f.titulo, autor=f.autor, edicion=f.edicion, tipo=f.tipo)
        for f in rows
    ]


@router.get("/fichas", response_model=list[FichaItem])
def list_admin_fichas(
    _admin: AuthenticatedUser = Depends(require_role("administrador")),
    db: Session = Depends(get_db),
) -> list[FichaItem]:
    rows = db.execute(
        select(Ficha, Enfermedad, Fuente)
        .join(Enfermedad, Ficha.enfermedad_id == Enfermedad.id)
        .join(Fuente, Ficha.fuente_id == Fuente.id)
        .order_by(Ficha.creado_en.desc())
    ).all()
    return [_to_item(f, e, fu) for f, e, fu in rows]


@router.post("/fichas", response_model=FichaItem, status_code=status.HTTP_201_CREATED)
def create_ficha(
    payload: FichaCreate,
    admin: AuthenticatedUser = Depends(require_role("administrador")),
    db: Session = Depends(get_db),
) -> FichaItem:
    enf = db.get(Enfermedad, payload.enfermedad_id)
    fuente = db.get(Fuente, payload.fuente_id)
    if enf is None or fuente is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Enfermedad o fuente bibliográfica no encontrada.",
        )

    max_ver = db.scalar(
        select(func.coalesce(func.max(Ficha.version), 0)).where(
            Ficha.enfermedad_id == payload.enfermedad_id
        )
    )
    next_ver = int(max_ver or 0) + 1
    estado_inicial = "en_revision" if payload.enviar_a_revision else "borrador"

    ficha = Ficha(
        enfermedad_id=payload.enfermedad_id,
        version=next_ver,
        contenido=payload.contenido.strip(),
        fuente_id=payload.fuente_id,
        pagina=payload.pagina.strip(),
        estado=estado_inicial,
        redactor_id=admin.id,
        revisor_id=None,
    )
    db.add(ficha)
    db.flush()
    registrar_auditoria(
        db,
        usuario_id=admin.id,
        accion="ADMIN_FICHA_CREATED",
        entidad="fichas",
        detalle={"ficha_id": ficha.id, "estado": ficha.estado},
    )
    db.commit()
    db.refresh(ficha)
    return _to_item(ficha, enf, fuente)


@router.patch("/fichas/{ficha_id}", response_model=FichaItem)
def update_ficha(
    ficha_id: int,
    payload: FichaUpdate,
    admin: AuthenticatedUser = Depends(require_role("administrador")),
    db: Session = Depends(get_db),
) -> FichaItem:
    row = db.execute(
        select(Ficha, Enfermedad, Fuente)
        .join(Enfermedad, Ficha.enfermedad_id == Enfermedad.id)
        .join(Fuente, Ficha.fuente_id == Fuente.id)
        .where(Ficha.id == ficha_id)
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ficha no encontrada.")

    ficha, enf, fuente = row
    if ficha.estado == "publicada":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede editar una ficha publicada; cree una nueva versión.",
        )
    if payload.contenido is not None:
        ficha.contenido = payload.contenido.strip()
    if payload.pagina is not None:
        ficha.pagina = payload.pagina.strip()
    if payload.estado in {"borrador", "en_revision", "archivada"}:
        ficha.estado = payload.estado

    registrar_auditoria(
        db,
        usuario_id=admin.id,
        accion="ADMIN_FICHA_UPDATED",
        entidad="fichas",
        detalle={"ficha_id": ficha.id, "estado": ficha.estado},
    )
    db.commit()
    db.refresh(ficha)
    return _to_item(ficha, enf, fuente)


@router.post("/fichas/{ficha_id}/publicar", response_model=FichaItem)
def publicar_ficha(
    ficha_id: int,
    admin: AuthenticatedUser = Depends(require_role("administrador")),
    db: Session = Depends(get_db),
) -> FichaItem:
    """Publica ficha validada por revisor distinto (RF12) e indexa fragmentos en pgvector."""
    row = db.execute(
        select(Ficha, Enfermedad, Fuente)
        .join(Enfermedad, Ficha.enfermedad_id == Enfermedad.id)
        .join(Fuente, Ficha.fuente_id == Fuente.id)
        .where(Ficha.id == ficha_id)
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ficha no encontrada.")

    ficha, enf, fuente = row
    if ficha.revisor_id is None or ficha.revisor_id == ficha.redactor_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La ficha requiere validación cruzada RF12 por un revisor distinto al redactor.",
        )

    # Archivar versión publicada previa si existe
    prev_published = db.scalars(
        select(Ficha).where(
            Ficha.enfermedad_id == ficha.enfermedad_id,
            Ficha.estado == "publicada",
            Ficha.id != ficha.id,
        )
    ).all()
    for prev in prev_published:
        prev.estado = "archivada"

    ficha.estado = "publicada"
    db.execute(delete(FichaFragmento).where(FichaFragmento.ficha_id == ficha.id))

    provider = get_ai_provider()
    chunks = chunk_clinical_text(ficha.contenido)
    for orden, texto_chunk in enumerate(chunks, start=1):
        emb = provider.generar_embedding(texto_chunk)
        db.add(
            FichaFragmento(
                ficha_id=ficha.id,
                orden=orden,
                texto=texto_chunk,
                embedding=emb,
                embedding_modelo=settings.embedding_model_name,
            )
        )

    registrar_auditoria(
        db,
        usuario_id=admin.id,
        accion="ADMIN_FICHA_PUBLISHED",
        entidad="fichas",
        detalle={"ficha_id": ficha.id, "fragmentos": len(chunks)},
    )
    db.commit()
    db.refresh(ficha)
    return _to_item(ficha, enf, fuente)
