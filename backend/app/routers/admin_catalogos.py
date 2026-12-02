"""Router administrativo de cargas CSV SAG (`SEC-010`) y bitácora inmutable (`P09`)."""

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import AuthenticatedUser, require_role, verify_csrf
from app.db.models import Auditoria, CargaDatos
from app.db.session import get_db
from app.domain.sag_csv import importar_sag_csv
from app.schemas.dosis_rag import AuditoriaItem, CargaDatosItem

router = APIRouter(
    prefix="/admin",
    tags=["admin-catalogos"],
    dependencies=[Depends(verify_csrf)],
)


@router.post("/cargas/sag-csv", response_model=CargaDatosItem, status_code=status.HTTP_201_CREATED)
async def upload_sag_csv(
    file: UploadFile = File(...),
    admin: AuthenticatedUser = Depends(require_role("administrador")),
    db: Session = Depends(get_db),
) -> CargaDatosItem:
    raw = await file.read()
    carga = importar_sag_csv(
        db,
        usuario_id=admin.id,
        filename=file.filename or "sag.csv",
        raw_bytes=raw,
    )
    return CargaDatosItem(
        id=carga.id,
        tipo=carga.tipo,
        archivo_nombre=carga.archivo_nombre,
        hash_sha256=carga.hash_sha256,
        filas_leidas=carga.filas_leidas,
        filas_cargadas=carga.filas_cargadas,
        filas_error=carga.filas_error,
        estado=carga.estado,
        creado_en=carga.creado_en,
    )


@router.get("/cargas", response_model=list[CargaDatosItem])
def list_cargas(
    _admin: AuthenticatedUser = Depends(require_role("administrador")),
    db: Session = Depends(get_db),
) -> list[CargaDatosItem]:
    rows = db.scalars(select(CargaDatos).order_by(CargaDatos.creado_en.desc()).limit(50)).all()
    return [
        CargaDatosItem(
            id=c.id,
            tipo=c.tipo,
            archivo_nombre=c.archivo_nombre,
            hash_sha256=c.hash_sha256,
            filas_leidas=c.filas_leidas,
            filas_cargadas=c.filas_cargadas,
            filas_error=c.filas_error,
            estado=c.estado,
            creado_en=c.creado_en,
        )
        for c in rows
    ]


@router.get("/auditoria", response_model=list[AuditoriaItem])
def list_auditoria(
    limit: int = Query(default=50, ge=1, le=200),
    _admin: AuthenticatedUser = Depends(require_role("administrador")),
    db: Session = Depends(get_db),
) -> list[AuditoriaItem]:
    rows = db.scalars(select(Auditoria).order_by(Auditoria.id.desc()).limit(limit)).all()
    return [
        AuditoriaItem(
            id=a.id,
            usuario_id=a.usuario_id,
            accion=a.accion,
            entidad=a.entidad,
            detalle=a.detalle,
            creado_en=a.creado_en,
        )
        for a in rows
    ]
