"""Esquemas Pydantic v2 para Pacientes (pgcrypto), Casos y Signos clínicos."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field


class PacienteCreate(BaseModel):
    nombre: str = Field(min_length=1, max_length=100)
    sexo: Literal["macho", "hembra", "desconocido"]
    fecha_nacimiento_aprox: date | None = None
    esterilizado: bool = False
    tutor_nombre: str = Field(min_length=2, max_length=120)
    tutor_contacto: str = Field(min_length=4, max_length=120)


class PacienteUpdate(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=100)
    sexo: Literal["macho", "hembra", "desconocido"] | None = None
    fecha_nacimiento_aprox: date | None = None
    esterilizado: bool | None = None
    tutor_nombre: str | None = Field(default=None, min_length=2, max_length=120)
    tutor_contacto: str | None = Field(default=None, min_length=4, max_length=120)


class PacienteResponse(BaseModel):
    id: uuid.UUID
    nombre: str
    sexo: str
    fecha_nacimiento_aprox: date | None
    esterilizado: bool
    tutor_nombre: str
    tutor_contacto: str
    creado_en: datetime


class SignoCatalogoItem(BaseModel):
    id: int
    codigo: str
    nombre: str
    sistema: str


class SignoExtraidoItem(BaseModel):
    signo_id: int
    codigo: str
    nombre: str
    sistema: str
    confianza: float


class CasoSignoInput(BaseModel):
    signo_id: int
    valor: str | None = Field(default=None, max_length=120)
    origen: Literal["guiado", "ia_confirmado"]


class CasoSignoItem(BaseModel):
    signo_id: int
    codigo: str
    nombre: str
    sistema: str
    valor: str | None
    origen: str


class CasoCreate(BaseModel):
    paciente_id: uuid.UUID | None = None
    tipo: Literal["emergencia", "consulta"]
    peso_kg: Decimal | None = Field(default=None, ge=Decimal("0.1"), le=Decimal("15.0"))
    texto_libre: str | None = Field(default=None, max_length=3000)
    anamnesis: dict[str, Any] = Field(default_factory=dict)


class CasoUpdate(BaseModel):
    estado: Literal["abierto", "con_sugerencias", "cerrado"] | None = None
    peso_kg: Decimal | None = Field(default=None, ge=Decimal("0.1"), le=Decimal("15.0"))
    texto_libre: str | None = Field(default=None, max_length=3000)
    anamnesis: dict[str, Any] | None = None


class CasoResponse(BaseModel):
    id: uuid.UUID
    paciente_id: uuid.UUID | None
    tipo: str
    estado: str
    peso_kg: Decimal | None
    texto_libre: str | None
    anamnesis: dict[str, Any]
    creado_en: datetime
    signos: list[CasoSignoItem] = Field(default_factory=list)


class ExtraccionSignosRequest(BaseModel):
    texto_libre: str = Field(min_length=3, max_length=3000)


class ExtraccionSignosResponse(BaseModel):
    texto_saneado: str
    signos_sugeridos: list[SignoExtraidoItem]
    requiere_confirmacion: bool = True
