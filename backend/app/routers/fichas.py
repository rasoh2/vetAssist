"""Router de revisión cruzada de fichas (`RF12`) para `usuario_salud` y `administrador`."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import registrar_auditoria
from app.core.deps import AuthenticatedUser, require_role, verify_csrf
from app.db.models import Enfermedad, Ficha, Fuente
from app.db.session import get_db
from app.schemas.fichas import FichaItem

router = APIRouter(
    prefix="/fichas",
    tags=["fichas"],
    dependencies=[Depends(verify_csrf)],
)


def _to_ficha_item(ficha: Ficha, enf: Enfermedad, fuente: Fuente) -> FichaItem:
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


@router.get("", response_model=list[FichaItem])
def list_fichas_por_estado(
    estado: str = Query(default="en_revision"),
    _user: AuthenticatedUser = Depends(require_role("usuario_salud", "administrador")),
    db: Session = Depends(get_db),
) -> list[FichaItem]:
    rows = db.execute(
        select(Ficha, Enfermedad, Fuente)
        .join(Enfermedad, Ficha.enfermedad_id == Enfermedad.id)
        .join(Fuente, Ficha.fuente_id == Fuente.id)
        .where(Ficha.estado == estado)
        .order_by(Ficha.creado_en.desc())
    ).all()
    return [_to_ficha_item(f, e, fu) for f, e, fu in rows]


@router.post("/{ficha_id}/validar", response_model=FichaItem)
def validar_ficha_cruzada(
    ficha_id: int,
    user: AuthenticatedUser = Depends(require_role("usuario_salud")),
    db: Session = Depends(get_db),
) -> FichaItem:
    """Revisión clínica cruzada RF12: el revisor debe ser distinto del redactor."""
    row = db.execute(
        select(Ficha, Enfermedad, Fuente)
        .join(Enfermedad, Ficha.enfermedad_id == Enfermedad.id)
        .join(Fuente, Ficha.fuente_id == Fuente.id)
        .where(Ficha.id == ficha_id)
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ficha no encontrada.")

    ficha, enf, fuente = row
    if ficha.estado != "en_revision":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Solo se pueden validar fichas en estado 'en_revision'.",
        )
    if ficha.redactor_id == user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Regla RF12: el redactor no puede auto-validar su propia ficha.",
        )

    ficha.revisor_id = user.id
    registrar_auditoria(
        db,
        usuario_id=user.id,
        accion="FICHA_VALIDATED_RF12",
        entidad="fichas",
        detalle={"ficha_id": ficha.id, "enfermedad_id": ficha.enfermedad_id},
    )
    db.commit()
    db.refresh(ficha)
    return _to_ficha_item(ficha, enf, fuente)
