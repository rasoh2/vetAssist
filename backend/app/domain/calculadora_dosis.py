"""Calculadora determinista de dosis felinas en `decimal.Decimal` (sin LLM, PU-02)."""

from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import registrar_auditoria
from app.db.models import CalculoDosis, Caso, DosisReferencia, Fuente, Medicamento

_MIN_PESO = Decimal("0.10")
_MAX_PESO = Decimal("15.00")
_Q4 = Decimal("0.0001")


def calcular_dosis_decimal(
    db: Session,
    *,
    caso: Caso,
    dosis_referencia_id: int,
    peso_kg: Decimal,
) -> dict[str, Any]:
    """Calcula rango terapéutico en mg y mL usando `Decimal` estricto y lo persiste."""
    peso = Decimal(peso_kg).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if peso < _MIN_PESO or peso > _MAX_PESO:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El peso felino debe estar entre 0.10 y 15.00 kg.",
        )

    row = db.execute(
        select(DosisReferencia, Medicamento, Fuente)
        .join(Medicamento, DosisReferencia.medicamento_id == Medicamento.id)
        .join(Fuente, DosisReferencia.fuente_id == Fuente.id)
        .where(DosisReferencia.id == dosis_referencia_id)
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dosis de referencia no encontrada.",
        )

    dref, med, fuente = row
    res_min_mg = (peso * Decimal(dref.dosis_min)).quantize(_Q4, rounding=ROUND_HALF_UP)
    res_max_mg = (peso * Decimal(dref.dosis_max)).quantize(_Q4, rounding=ROUND_HALF_UP)

    res_min_ml: Decimal | None = None
    res_max_ml: Decimal | None = None
    if med.concentracion_mg_ml is not None and med.concentracion_mg_ml > 0:
        conc = Decimal(med.concentracion_mg_ml)
        res_min_ml = (res_min_mg / conc).quantize(_Q4, rounding=ROUND_HALF_UP)
        res_max_ml = (res_max_mg / conc).quantize(_Q4, rounding=ROUND_HALF_UP)

    registro = CalculoDosis(
        caso_id=caso.id,
        dosis_referencia_id=dref.id,
        peso_kg=peso,
        resultado_min_mg=res_min_mg,
        resultado_max_mg=res_max_mg,
        resultado_min_ml=res_min_ml,
        resultado_max_ml=res_max_ml,
    )
    db.add(registro)
    db.flush()

    alerta_sag = (
        f"Registro SAG {med.registro_sag} ({med.condicion_venta})"
        if med.activo
        else f"ALERTA: Registro SAG {med.registro_sag} INACTIVO"
    )
    registrar_auditoria(
        db,
        usuario_id=caso.usuario_id,
        accion="DOSIS_CALCULATED",
        entidad="calculos_dosis",
        detalle={"calculo_id": registro.id, "medicamento": med.nombre_comercial},
    )
    db.commit()
    db.refresh(registro)

    return {
        "id": registro.id,
        "caso_id": caso.id,
        "medicamento": med.nombre_comercial,
        "principio_activo": med.principio_activo,
        "registro_sag": med.registro_sag,
        "via": dref.via,
        "peso_kg": peso,
        "resultado_min_mg": res_min_mg,
        "resultado_max_mg": res_max_mg,
        "resultado_min_ml": res_min_ml,
        "resultado_max_ml": res_max_ml,
        "alerta_sag": alerta_sag,
        "fuente": f"{fuente.titulo} ({fuente.autor})",
        "creado_en": registro.creado_en,
    }
