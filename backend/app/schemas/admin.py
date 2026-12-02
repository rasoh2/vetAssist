"""Esquemas Pydantic v2 para gestión administrativa de usuarios (P08)."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class AdminUserCreate(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    nombre: str = Field(min_length=2, max_length=120)
    rol: Literal["usuario_salud", "administrador"]
    perfil_clinico: Literal["veterinario", "enfermero"] | None = None

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        email = v.strip().lower()
        if "@" not in email or "." not in email.split("@")[-1]:
            raise ValueError("Formato de correo inválido.")
        return email

    @model_validator(mode="after")
    def check_perfil_rol(self) -> "AdminUserCreate":
        if self.rol == "usuario_salud" and self.perfil_clinico is None:
            raise ValueError("usuario_salud requiere perfil_clinico ('veterinario' o 'enfermero').")
        if self.rol == "administrador" and self.perfil_clinico is not None:
            raise ValueError("administrador no debe tener perfil_clinico.")
        return self


class AdminUserUpdate(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=120)
    activo: bool | None = None
    perfil_clinico: Literal["veterinario", "enfermero"] | None = None


class AdminUserItem(BaseModel):
    id: uuid.UUID
    email: str
    nombre: str
    rol: str
    perfil_clinico: str | None
    activo: bool
    debe_cambiar_clave: bool
    bloqueada: bool
    intentos_fallidos: int
    creado_en: datetime


class AdminUserWithTempPassword(BaseModel):
    usuario: AdminUserItem
    clave_temporal: str
    expira_en: datetime
