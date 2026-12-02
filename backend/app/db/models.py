"""Modelos SQLAlchemy 2.x alineados 1:1 con la migración 0001_initial_schema (18 tablas)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    Numeric,
    SmallInteger,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Clase base declarativa de VetAssist."""


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    nombre: Mapped[str] = mapped_column(Text, unique=True, nullable=False)


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid()
    )
    email: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(Text, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    rol_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False
    )
    perfil_clinico: Mapped[str | None] = mapped_column(Text, nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    debe_cambiar_clave: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    clave_temporal_expira_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    intentos_fallidos: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0"
    )
    bloqueado_hasta: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    bloqueada: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    token_version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    creado_por: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True
    )
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Paciente(Base):
    __tablename__ = "pacientes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid()
    )
    nombre: Mapped[str] = mapped_column(Text, nullable=False)
    sexo: Mapped[str] = mapped_column(Text, nullable=False)
    fecha_nacimiento_aprox: Mapped[date | None] = mapped_column(Date, nullable=True)
    esterilizado: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    tutor_nombre: Mapped[str] = mapped_column(Text, nullable=False)
    tutor_contacto_cifrado: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    creado_por: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False
    )
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Caso(Base):
    __tablename__ = "casos"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid()
    )
    paciente_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("pacientes.id", ondelete="RESTRICT"), nullable=True
    )
    usuario_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False
    )
    tipo: Mapped[str] = mapped_column(Text, nullable=False)
    estado: Mapped[str] = mapped_column(Text, nullable=False, server_default="abierto")
    peso_kg: Mapped[Decimal | None] = mapped_column(Numeric(4, 2), nullable=True)
    texto_libre: Mapped[str | None] = mapped_column(Text, nullable=True)
    anamnesis: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default="{}"
    )
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Signo(Base):
    __tablename__ = "signos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(Text, nullable=False)
    sistema: Mapped[str] = mapped_column(Text, nullable=False)


class CasoSigno(Base):
    __tablename__ = "caso_signos"

    caso_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("casos.id", ondelete="CASCADE"), primary_key=True
    )
    signo_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("signos.id", ondelete="RESTRICT"), primary_key=True
    )
    valor: Mapped[str | None] = mapped_column(Text, nullable=True)
    origen: Mapped[str] = mapped_column(Text, nullable=False)


class Enfermedad(Base):
    __tablename__ = "enfermedades"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(Text, nullable=False)
    es_emergencia: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")


class EnfermedadSigno(Base):
    __tablename__ = "enfermedad_signos"

    enfermedad_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("enfermedades.id", ondelete="RESTRICT"), primary_key=True
    )
    signo_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("signos.id", ondelete="RESTRICT"), primary_key=True
    )
    peso_regla: Mapped[Decimal] = mapped_column(Numeric(4, 3), nullable=False)


class Fuente(Base):
    __tablename__ = "fuentes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    titulo: Mapped[str] = mapped_column(Text, nullable=False)
    autor: Mapped[str] = mapped_column(Text, nullable=False)
    edicion: Mapped[str | None] = mapped_column(Text, nullable=True)
    tipo: Mapped[str] = mapped_column(Text, nullable=False)


class Ficha(Base):
    __tablename__ = "fichas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    enfermedad_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("enfermedades.id", ondelete="RESTRICT"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    contenido: Mapped[str] = mapped_column(Text, nullable=False)
    fuente_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("fuentes.id", ondelete="RESTRICT"), nullable=False
    )
    pagina: Mapped[str] = mapped_column(Text, nullable=False)
    estado: Mapped[str] = mapped_column(Text, nullable=False)
    redactor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False
    )
    revisor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=True
    )
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class FichaFragmento(Base):
    __tablename__ = "ficha_fragmentos"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    ficha_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("fichas.id", ondelete="CASCADE"), nullable=False
    )
    orden: Mapped[int] = mapped_column(Integer, nullable=False)
    texto: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(1536), nullable=False)
    embedding_modelo: Mapped[str] = mapped_column(Text, nullable=False)


class Sugerencia(Base):
    __tablename__ = "sugerencias"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    caso_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("casos.id", ondelete="CASCADE"), nullable=False
    )
    enfermedad_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("enfermedades.id", ondelete="RESTRICT"), nullable=False
    )
    ficha_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("fichas.id", ondelete="RESTRICT"), nullable=False
    )
    puntaje: Mapped[Decimal] = mapped_column(Numeric(6, 3), nullable=False)
    posicion: Mapped[int] = mapped_column(Integer, nullable=False)
    explicacion: Mapped[str] = mapped_column(Text, nullable=False)
    citas: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, server_default="[]"
    )


class Medicamento(Base):
    __tablename__ = "medicamentos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre_comercial: Mapped[str] = mapped_column(Text, nullable=False)
    principio_activo: Mapped[str] = mapped_column(Text, nullable=False)
    registro_sag: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    concentracion_mg_ml: Mapped[Decimal | None] = mapped_column(Numeric(10, 4), nullable=True)
    condicion_venta: Mapped[str] = mapped_column(Text, nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")


class DosisReferencia(Base):
    __tablename__ = "dosis_referencia"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    medicamento_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("medicamentos.id", ondelete="RESTRICT"), nullable=False
    )
    fuente_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("fuentes.id", ondelete="RESTRICT"), nullable=False
    )
    via: Mapped[str] = mapped_column(Text, nullable=False)
    dosis_min: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    dosis_max: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    unidad: Mapped[str] = mapped_column(Text, nullable=False)


class CalculoDosis(Base):
    __tablename__ = "calculos_dosis"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    caso_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("casos.id", ondelete="CASCADE"), nullable=False
    )
    dosis_referencia_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("dosis_referencia.id", ondelete="RESTRICT"), nullable=False
    )
    peso_kg: Mapped[Decimal] = mapped_column(Numeric(4, 2), nullable=False)
    resultado_min_mg: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    resultado_max_mg: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    resultado_min_ml: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    resultado_max_ml: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class ChatMensaje(Base):
    __tablename__ = "chat_mensajes"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    caso_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("casos.id", ondelete="CASCADE"), nullable=False
    )
    autor: Mapped[str] = mapped_column(Text, nullable=False)
    contenido: Mapped[str] = mapped_column(Text, nullable=False)
    citas: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, server_default="[]"
    )
    sin_respaldo: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Auditoria(Base):
    __tablename__ = "auditoria"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    usuario_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=True
    )
    accion: Mapped[str] = mapped_column(Text, nullable=False)
    entidad: Mapped[str] = mapped_column(Text, nullable=False)
    detalle: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default="{}"
    )
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class CargaDatos(Base):
    __tablename__ = "cargas_datos"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    usuario_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False
    )
    tipo: Mapped[str] = mapped_column(Text, nullable=False)
    archivo_nombre: Mapped[str] = mapped_column(Text, nullable=False)
    hash_sha256: Mapped[str] = mapped_column(Text, nullable=False)
    filas_leidas: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    filas_cargadas: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    filas_error: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    errores: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, server_default="[]"
    )
    estado: Mapped[str] = mapped_column(Text, nullable=False)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
