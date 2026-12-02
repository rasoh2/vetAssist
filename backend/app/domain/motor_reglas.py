"""Motor de reglas clínico 100 % determinista (sin LLM, PU-01)."""

from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.audit import registrar_auditoria
from app.db.models import (
    Caso,
    CasoSigno,
    Enfermedad,
    EnfermedadSigno,
    Ficha,
    Fuente,
    Signo,
    Sugerencia,
)


def calcular_ranking_determinista(db: Session, caso: Caso) -> list[dict[str, Any]]:
    """Calcula y persiste sugerencias diagnósticas deterministas para un caso clínico."""
    caso_signos_rows = db.execute(
        select(CasoSigno.signo_id, Signo.nombre)
        .join(Signo, CasoSigno.signo_id == Signo.id)
        .where(CasoSigno.caso_id == caso.id)
    ).all()
    if not caso_signos_rows:
        return []

    present_ids = {row[0] for row in caso_signos_rows}
    signo_names = {row[0]: row[1] for row in caso_signos_rows}

    published_rows = db.execute(
        select(Enfermedad, Ficha, Fuente)
        .join(Ficha, Ficha.enfermedad_id == Enfermedad.id)
        .join(Fuente, Ficha.fuente_id == Fuente.id)
        .where(Ficha.estado == "publicada")
        .order_by(Enfermedad.id.asc())
    ).all()

    scored: list[dict[str, Any]] = []
    for enfermedad, ficha, fuente in published_rows:
        reglas = db.scalars(
            select(EnfermedadSigno).where(EnfermedadSigno.enfermedad_id == enfermedad.id)
        ).all()
        if not reglas:
            continue

        peso_total = sum((Decimal(r.peso_regla) for r in reglas), Decimal("0"))
        if peso_total <= 0:
            continue

        matched_rules = [r for r in reglas if r.signo_id in present_ids]
        if not matched_rules:
            continue

        peso_match = sum((Decimal(r.peso_regla) for r in matched_rules), Decimal("0"))
        puntaje = ((peso_match / peso_total) * Decimal("100")).quantize(
            Decimal("0.001"), rounding=ROUND_HALF_UP
        )
        matched_names = [signo_names[r.signo_id] for r in matched_rules]

        explicacion = (
            f"Coincidencia determinista en {len(matched_rules)}/{len(reglas)} signos clave: "
            f"{', '.join(matched_names)}."
        )
        if enfermedad.es_emergencia:
            explicacion = f"[ATENCIÓN PRIORITARIA] {explicacion}"

        citas = [
            {
                "ficha_id": ficha.id,
                "fuente": fuente.titulo,
                "autor": fuente.autor,
                "pagina": ficha.pagina,
            }
        ]
        scored.append(
            {
                "enfermedad_id": enfermedad.id,
                "enfermedad_codigo": enfermedad.codigo,
                "enfermedad_nombre": enfermedad.nombre,
                "es_emergencia": enfermedad.es_emergencia,
                "ficha_id": ficha.id,
                "puntaje": puntaje,
                "explicacion": explicacion,
                "citas": citas,
            }
        )

    scored.sort(
        key=lambda item: (-item["puntaje"], not item["es_emergencia"], item["enfermedad_id"])
    )

    db.execute(delete(Sugerencia).where(Sugerencia.caso_id == caso.id))
    for pos, item in enumerate(scored, start=1):
        db.add(
            Sugerencia(
                caso_id=caso.id,
                enfermedad_id=item["enfermedad_id"],
                ficha_id=item["ficha_id"],
                puntaje=item["puntaje"],
                posicion=pos,
                explicacion=item["explicacion"],
                citas=item["citas"],
            )
        )
        item["posicion"] = pos

    caso.estado = "con_sugerencias"
    registrar_auditoria(
        db,
        usuario_id=caso.usuario_id,
        accion="CASO_SUGERENCIAS_CALCULADAS",
        entidad="sugerencias",
        detalle={"caso_id": str(caso.id), "total": len(scored)},
    )
    db.commit()
    return scored
