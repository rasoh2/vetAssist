"""Esquemas Pydantic v2 para autenticación y cambio de contraseña."""

import uuid

from pydantic import BaseModel, Field, field_validator


def validate_password_policy(password: str) -> str:
    """Valida complejidad mínima (>= 12 chars, mayúscula, minúscula, dígito, símbolo)."""
    if len(password) < 12:
        raise ValueError("La contraseña debe tener al menos 12 caracteres.")
    if not any(c.isupper() for c in password):
        raise ValueError("La contraseña debe incluir al menos una letra mayúscula.")
    if not any(c.islower() for c in password):
        raise ValueError("La contraseña debe incluir al menos una letra minúscula.")
    if not any(c.isdigit() for c in password):
        raise ValueError("La contraseña debe incluir al menos un número.")
    if not any(not c.isalnum() for c in password):
        raise ValueError("La contraseña debe incluir al menos un símbolo.")
    return password


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=256)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=12, max_length=256)

    @field_validator("new_password")
    @classmethod
    def check_policy(cls, v: str) -> str:
        return validate_password_policy(v)


class UserProfileResponse(BaseModel):
    id: uuid.UUID
    email: str
    nombre: str
    rol: str
    perfil_clinico: str | None
    debe_cambiar_clave: bool
