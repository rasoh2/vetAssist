"""Esquemas Pydantic v2 para Fichas clínicas, Revisión RF12 y Sugerencias P06."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field


class EnfermedadItem(BaseModel):
    id: int
    codigo: str
    nombre: str
    es_emergencia: bool


class FuenteItem(BaseModel):
    id: int
    titulo: str
    autor: str
    edicion: str | None
    tipo: str


class FichaCreate(BaseModel):
    enfermedad_id: int
    contenido: str = Field(min_length=20, max_length=15000)
    fuente_id: int
    pagina: str = Field(min_length=1, max_length=40)
    enviar_a_revision: bool = True


class FichaUpdate(BaseModel):
    contenido: str | None = Field(default=None, min_length=20, max_length=15000)
    pagina: str | None = Field(default=None, min_length=1, max_length=40)
    estado: str | None = None


class FichaItem(BaseModel):
    id: int
    enfermedad_id: int
    enfermedad_nombre: str
    version: int
    contenido: str
    fuente_id: int
    fuente_titulo: str
    pagina: str
    estado: str
    redactor_id: uuid.UUID
    revisor_id: uuid.UUID | None
    creado_en: datetime


class SugerenciaResponse(BaseModel):
    posicion: int
    enfermedad_id: int
    enfermedad_codigo: str
    enfermedad_nombre: str
    es_emergencia: bool
    ficha_id: int
    puntaje: Decimal
    explicacion: str
    citas: list[dict[str, Any]]
    rotulo: str = "Sugerencia Clínica"
