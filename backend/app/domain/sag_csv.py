"""Importador CSV/Excel-HTML del SAG con validación SEC-010 y UPSERT idempotente."""

import csv
import hashlib
import io
import re
import uuid
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import registrar_auditoria
from app.db.models import CargaDatos, Medicamento

MAX_CSV_BYTES = 5 * 1024 * 1024
_DANGEROUS_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
_REQUIRED_CSV_COLS = {
    "registro_sag",
    "nombre_comercial",
    "principio_activo",
    "concentracion_mg_ml",
    "condicion_venta",
    "activo",
}
_SAG_HTML_COLS = {
    "Registro",
    "Nombre comercial",
    "Especies",
    "Principios Activos",
    "Condición de Venta",
}
_MG_ML_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*mg\s*/\s*ml", flags=re.IGNORECASE)


class _SagHtmlTableParser(HTMLParser):
    """Parser de tabla HTML exportada por `medicamentos.sag.gob.cl`."""

    def __init__(self) -> None:
        super().__init__()
        self.rows: list[list[str]] = []
        self._cur_row: list[str] | None = None
        self._cur_cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t == "tr":
            self._cur_row = []
        elif t in {"td", "th"} and self._cur_row is not None:
            self._cur_cell = []

    def handle_data(self, data: str) -> None:
        if self._cur_cell is not None:
            self._cur_cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in {"td", "th"} and self._cur_cell is not None and self._cur_row is not None:
            cleaned = " ".join("".join(self._cur_cell).replace("\xa0", " ").split())
            self._cur_row.append(cleaned)
            self._cur_cell = None
        elif t == "tr" and self._cur_row is not None:
            if any(self._cur_row):
                self.rows.append(self._cur_row)
            self._cur_row = None


def _check_sec010_cell(value: str, row_num: int, col: str) -> str:
    stripped = value.strip()
    if stripped.startswith(_DANGEROUS_PREFIXES):
        raise ValueError(f"Fila {row_num}, columna '{col}': prefijo peligroso SEC-010.")
    return stripped


def _extract_mg_ml(text_val: str) -> Decimal | None:
    match = _MG_ML_RE.search(text_val)
    if not match:
        return None
    val = Decimal(match.group(1).replace(",", "."))
    return val if val > 0 else None


def _parse_sag_html_rows(
    text_html: str,
) -> tuple[int, list[dict[str, object]], list[dict[str, object]]]:
    parser = _SagHtmlTableParser()
    parser.feed(text_html)
    if not parser.rows or not _SAG_HTML_COLS.issubset(set(parser.rows[0])):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "El archivo Excel/HTML no coincide con el formato oficial "
                "de Listado Excel del SAG."
            ),
        )
    headers = parser.rows[0]
    col_idx = {h: i for i, h in enumerate(headers)}
    parsed: list[dict[str, object]] = []
    errores: list[dict[str, object]] = []
    filas_leidas = 0

    for idx, raw_row in enumerate(parser.rows[1:], start=2):
        if len(raw_row) < len(headers):
            continue
        filas_leidas += 1
        especies = raw_row[col_idx["Especies"]].lower()
        if "gato" not in especies and "felin" not in especies:
            continue
        try:
            reg = _check_sec010_cell(raw_row[col_idx["Registro"]], idx, "Registro")
            nom_com = _check_sec010_cell(
                raw_row[col_idx["Nombre comercial"]], idx, "Nombre comercial"
            )
            nom_gen = (
                _check_sec010_cell(raw_row[col_idx["Nombre Genérico"]], idx, "Nombre Genérico")
                if "Nombre Genérico" in col_idx
                else ""
            )
            prin = _check_sec010_cell(
                raw_row[col_idx["Principios Activos"]], idx, "Principios Activos"
            )
            cond = _check_sec010_cell(
                raw_row[col_idx["Condición de Venta"]], idx, "Condición de Venta"
            )
            nombre_final = nom_gen if (not nom_com or nom_com.lower() == "no tiene") else nom_com
            if not reg or not nombre_final or not prin or not cond:
                continue
            parsed.append(
                {
                    "registro_sag": f"SAG-{reg}" if not reg.upper().startswith("SAG-") else reg,
                    "nombre_comercial": nombre_final,
                    "principio_activo": prin,
                    "concentracion_mg_ml": _extract_mg_ml(nom_gen or nombre_final),
                    "condicion_venta": cond,
                    "activo": True,
                }
            )
        except ValueError as err:
            errores.append({"fila": idx, "error": str(err)})

    return filas_leidas, parsed, errores


def _parse_csv_rows(text_csv: str) -> tuple[int, list[dict[str, object]], list[dict[str, object]]]:
    reader = csv.DictReader(io.StringIO(text_csv))
    if not reader.fieldnames or not _REQUIRED_CSV_COLS.issubset(set(reader.fieldnames)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Columnas requeridas: {', '.join(sorted(_REQUIRED_CSV_COLS))}",
        )
    filas_leidas = 0
    parsed: list[dict[str, object]] = []
    errores: list[dict[str, object]] = []

    for idx, row in enumerate(reader, start=2):
        filas_leidas += 1
        try:
            reg = _check_sec010_cell(row.get("registro_sag") or "", idx, "registro_sag")
            nom = _check_sec010_cell(row.get("nombre_comercial") or "", idx, "nombre_comercial")
            prin = _check_sec010_cell(row.get("principio_activo") or "", idx, "principio_activo")
            cond = _check_sec010_cell(row.get("condicion_venta") or "", idx, "condicion_venta")
            conc_raw = _check_sec010_cell(
                row.get("concentracion_mg_ml") or "", idx, "concentracion_mg_ml"
            )
            act_raw = _check_sec010_cell(row.get("activo") or "true", idx, "activo").lower()

            if not reg or not nom or not prin or not cond:
                raise ValueError(f"Fila {idx}: campos obligatorios vacíos.")

            conc: Decimal | None = None
            if conc_raw:
                try:
                    conc = Decimal(conc_raw)
                except InvalidOperation as exc:
                    raise ValueError(f"Fila {idx}: concentración inválida '{conc_raw}'.") from exc
                if conc <= 0:
                    raise ValueError(f"Fila {idx}: concentración debe ser > 0.")

            activo = act_raw in {"true", "1", "si", "sí", "activo"}
            parsed.append(
                {
                    "registro_sag": reg,
                    "nombre_comercial": nom,
                    "principio_activo": prin,
                    "concentracion_mg_ml": conc,
                    "condicion_venta": cond,
                    "activo": activo,
                }
            )
        except ValueError as err:
            errores.append({"fila": idx, "error": str(err)})

    return filas_leidas, parsed, errores


def importar_sag_csv(
    db: Session,
    *,
    usuario_id: uuid.UUID,
    filename: str,
    raw_bytes: bytes,
) -> CargaDatos:
    """Valida UTF-8, <= 5 MB, SEC-010 y ejecuta UPSERT idempotente por `registro_sag`."""
    if len(raw_bytes) > MAX_CSV_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo supera el máximo permitido de 5 MB.",
        )

    sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
    try:
        decoded = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        carga_err = CargaDatos(
            usuario_id=usuario_id,
            tipo="sag_csv",
            archivo_nombre=filename,
            hash_sha256=sha256_hex,
            filas_leidas=0,
            filas_cargadas=0,
            filas_error=1,
            errores=[{"fila": 0, "error": "Codificación debe ser UTF-8"}],
            estado="rechazada",
        )
        db.add(carga_err)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo debe estar codificado en UTF-8.",
        ) from exc

    is_html_xls = "<table" in decoded[:2000].lower() or "<html" in decoded[:2000].lower()
    if is_html_xls:
        filas_leidas, parsed_rows, errores = _parse_sag_html_rows(decoded)
    else:
        filas_leidas, parsed_rows, errores = _parse_csv_rows(decoded)

    if errores:
        carga_bad = CargaDatos(
            usuario_id=usuario_id,
            tipo="sag_csv",
            archivo_nombre=filename,
            hash_sha256=sha256_hex,
            filas_leidas=filas_leidas,
            filas_cargadas=0,
            filas_error=len(errores),
            errores=errores,
            estado="rechazada",
        )
        db.add(carga_bad)
        registrar_auditoria(
            db,
            usuario_id=usuario_id,
            accion="ADMIN_SAG_CSV_REJECTED",
            entidad="cargas_datos",
            detalle={"archivo": filename, "errores": len(errores)},
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Carga rechazada por {len(errores)} error(es) de validación SEC-010.",
        )

    filas_cargadas = 0
    for item in parsed_rows:
        reg_sag = str(item["registro_sag"])
        med = db.scalar(select(Medicamento).where(Medicamento.registro_sag == reg_sag))
        if med is None:
            db.add(Medicamento(**item))
        else:
            med.nombre_comercial = str(item["nombre_comercial"])
            med.principio_activo = str(item["principio_activo"])
            med.concentracion_mg_ml = item["concentracion_mg_ml"]  # type: ignore[assignment]
            med.condicion_venta = str(item["condicion_venta"])
            med.activo = bool(item["activo"])
        filas_cargadas += 1

    carga_ok = CargaDatos(
        usuario_id=usuario_id,
        tipo="sag_csv",
        archivo_nombre=filename,
        hash_sha256=sha256_hex,
        filas_leidas=filas_leidas,
        filas_cargadas=filas_cargadas,
        filas_error=0,
        errores=[],
        estado="completada",
    )
    db.add(carga_ok)
    registrar_auditoria(
        db,
        usuario_id=usuario_id,
        accion="ADMIN_SAG_CSV_IMPORTED",
        entidad="cargas_datos",
        detalle={"archivo": filename, "sha256": sha256_hex, "cargadas": filas_cargadas},
    )
    db.commit()
    db.refresh(carga_ok)
    return carga_ok
