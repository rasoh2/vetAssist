"""Esquemas Pydantic v2 para Dosis, Medicamentos, Chat RAG, Cargas SAG y Auditoría."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field


class DosisRefItem(BaseModel):
    id: int
    via: str
    dosis_min: Decimal
    dosis_max: Decimal
    unidad: str


class MedicamentoItem(BaseModel):
    id: int
    nombre_comercial: str
    principio_activo: str
    registro_sag: str
    concentracion_mg_ml: Decimal | None
    condicion_venta: str
    activo: bool
    dosis_referencia: list[DosisRefItem] = Field(default_factory=list)


class CalculoDosisRequest(BaseModel):
    caso_id: uuid.UUID
    dosis_referencia_id: int
    peso_kg: Decimal = Field(ge=Decimal("0.1"), le=Decimal("15.0"))


class CalculoDosisResponse(BaseModel):
    id: int
    caso_id: uuid.UUID
    medicamento: str
    principio_activo: str
    registro_sag: str
    via: str
    peso_kg: Decimal
    resultado_min_mg: Decimal
    resultado_max_mg: Decimal
    resultado_min_ml: Decimal | None
    resultado_max_ml: Decimal | None
    alerta_sag: str
    fuente: str
    creado_en: datetime


class ChatPreguntaRequest(BaseModel):
    pregunta: str = Field(min_length=3, max_length=1500)


class ChatMensajeResponse(BaseModel):
    id: int
    autor: str
    contenido: str
    citas: list[dict[str, Any]]
    sin_respaldo: bool
    creado_en: datetime


class CargaDatosItem(BaseModel):
    id: int
    tipo: str
    archivo_nombre: str
    hash_sha256: str
    filas_leidas: int
    filas_cargadas: int
    filas_error: int
    estado: str
    creado_en: datetime


class AuditoriaItem(BaseModel):
    id: int
    usuario_id: uuid.UUID | None
    accion: str
    entidad: str
    detalle: dict[str, Any]
    creado_en: datetime
