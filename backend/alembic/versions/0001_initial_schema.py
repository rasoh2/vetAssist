"""Esquema inicial VetAssist PostgreSQL 16 (18 tablas, 24 FKs, pgvector, pgcrypto, triggers).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-11-25
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UPGRADE_SQL = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 1. roles
CREATE TABLE roles (
  id     smallint PRIMARY KEY,
  nombre text NOT NULL UNIQUE CHECK (nombre IN ('usuario_salud', 'administrador'))
);

-- 2. usuarios
CREATE TABLE usuarios (
  id                       uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  email                    text NOT NULL UNIQUE,
  nombre                   text NOT NULL,
  password_hash            text NOT NULL,
  rol_id                   smallint NOT NULL REFERENCES roles(id) ON DELETE RESTRICT,
  perfil_clinico           text,
  activo                   boolean NOT NULL DEFAULT true,
  debe_cambiar_clave       boolean NOT NULL DEFAULT false,
  clave_temporal_expira_en timestamptz,
  intentos_fallidos        integer NOT NULL DEFAULT 0 CHECK (intentos_fallidos >= 0),
  bloqueado_hasta          timestamptz,
  bloqueada                boolean NOT NULL DEFAULT false,
  token_version            integer NOT NULL DEFAULT 0 CHECK (token_version >= 0),
  creado_por               uuid REFERENCES usuarios(id) ON DELETE SET NULL,
  creado_en                timestamptz NOT NULL DEFAULT now(),
  CHECK (
    (rol_id = 1 AND perfil_clinico IN ('veterinario', 'enfermero'))
    OR (rol_id = 2 AND perfil_clinico IS NULL)
  )
);

CREATE OR REPLACE FUNCTION validar_perfil_rol_usuario()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  v_rol text;
BEGIN
  SELECT nombre INTO v_rol FROM roles WHERE id = NEW.rol_id;
  IF v_rol = 'usuario_salud' AND (NEW.perfil_clinico IS NULL OR NEW.perfil_clinico NOT IN ('veterinario', 'enfermero')) THEN
    RAISE EXCEPTION 'usuario_salud requiere perfil_clinico veterinario o enfermero';
  END IF;
  IF v_rol = 'administrador' AND NEW.perfil_clinico IS NOT NULL THEN
    RAISE EXCEPTION 'administrador no debe tener perfil_clinico';
  END IF;
  RETURN NEW;
END;
$$;

CREATE TRIGGER trg_usuarios_perfil_rol
  BEFORE INSERT OR UPDATE ON usuarios
  FOR EACH ROW EXECUTE FUNCTION validar_perfil_rol_usuario();

-- 3. pacientes
CREATE TABLE pacientes (
  id                     uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  nombre                 text NOT NULL,
  sexo                   text NOT NULL CHECK (sexo IN ('macho', 'hembra', 'desconocido')),
  fecha_nacimiento_aprox date,
  esterilizado           boolean NOT NULL DEFAULT false,
  tutor_nombre           text NOT NULL,
  tutor_contacto_cifrado bytea NOT NULL,
  creado_por             uuid NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
  creado_en              timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX idx_pacientes_creado_por ON pacientes (creado_por);

-- 4. casos
CREATE TABLE casos (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  paciente_id uuid REFERENCES pacientes(id) ON DELETE RESTRICT,
  usuario_id  uuid NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
  tipo        text NOT NULL CHECK (tipo IN ('emergencia', 'consulta')),
  estado      text NOT NULL DEFAULT 'abierto' CHECK (estado IN ('abierto', 'con_sugerencias', 'cerrado')),
  peso_kg     numeric(4,2) CHECK (peso_kg IS NULL OR (peso_kg >= 0.1 AND peso_kg <= 15.0)),
  texto_libre text,
  anamnesis   jsonb NOT NULL DEFAULT '{}'::jsonb,
  creado_en   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX idx_casos_usuario_id ON casos (usuario_id);
CREATE INDEX idx_casos_paciente_id ON casos (paciente_id);
CREATE INDEX idx_casos_anamnesis_gin ON casos USING gin (anamnesis jsonb_path_ops);

-- 5. signos
CREATE TABLE signos (
  id      integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  codigo  text NOT NULL UNIQUE,
  nombre  text NOT NULL,
  sistema text NOT NULL
);

-- 6. caso_signos
CREATE TABLE caso_signos (
  caso_id  uuid NOT NULL REFERENCES casos(id) ON DELETE CASCADE,
  signo_id integer NOT NULL REFERENCES signos(id) ON DELETE RESTRICT,
  valor    text,
  origen   text NOT NULL CHECK (origen IN ('guiado', 'ia_confirmado')),
  PRIMARY KEY (caso_id, signo_id)
);

-- 7. enfermedades
CREATE TABLE enfermedades (
  id            integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  codigo        text NOT NULL UNIQUE,
  nombre        text NOT NULL,
  es_emergencia boolean NOT NULL DEFAULT false
);

-- 8. enfermedad_signos
CREATE TABLE enfermedad_signos (
  enfermedad_id integer NOT NULL REFERENCES enfermedades(id) ON DELETE RESTRICT,
  signo_id      integer NOT NULL REFERENCES signos(id) ON DELETE RESTRICT,
  peso_regla    numeric(4,3) NOT NULL CHECK (peso_regla > 0 AND peso_regla <= 1),
  PRIMARY KEY (enfermedad_id, signo_id)
);

-- 9. fuentes
CREATE TABLE fuentes (
  id      integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  titulo  text NOT NULL,
  autor   text NOT NULL,
  edicion text,
  tipo    text NOT NULL CHECK (tipo IN ('libro', 'articulo', 'registro_sag'))
);

-- 10. fichas
CREATE TABLE fichas (
  id            integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  enfermedad_id integer NOT NULL REFERENCES enfermedades(id) ON DELETE RESTRICT,
  version       integer NOT NULL CHECK (version > 0),
  contenido     text NOT NULL,
  fuente_id     integer NOT NULL REFERENCES fuentes(id) ON DELETE RESTRICT,
  pagina        text NOT NULL,
  estado        text NOT NULL CHECK (estado IN ('borrador', 'en_revision', 'publicada', 'archivada')),
  redactor_id   uuid NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
  revisor_id    uuid REFERENCES usuarios(id) ON DELETE RESTRICT,
  creado_en     timestamptz NOT NULL DEFAULT now(),
  UNIQUE (enfermedad_id, version),
  CHECK (revisor_id IS NULL OR revisor_id <> redactor_id),
  CHECK (estado <> 'publicada' OR revisor_id IS NOT NULL)
);
CREATE UNIQUE INDEX uq_fichas_una_publicada
  ON fichas (enfermedad_id) WHERE estado = 'publicada';

-- 11. ficha_fragmentos
CREATE TABLE ficha_fragmentos (
  id               bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  ficha_id         integer NOT NULL REFERENCES fichas(id) ON DELETE CASCADE,
  orden            integer NOT NULL CHECK (orden > 0),
  texto            text NOT NULL,
  embedding        vector(1536) NOT NULL,
  embedding_modelo text NOT NULL,
  UNIQUE (ficha_id, orden)
);
CREATE INDEX idx_fragmentos_embedding_hnsw
  ON ficha_fragmentos USING hnsw (embedding vector_cosine_ops);

-- 12. sugerencias
CREATE TABLE sugerencias (
  id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  caso_id       uuid NOT NULL REFERENCES casos(id) ON DELETE CASCADE,
  enfermedad_id integer NOT NULL REFERENCES enfermedades(id) ON DELETE RESTRICT,
  ficha_id      integer NOT NULL REFERENCES fichas(id) ON DELETE RESTRICT,
  puntaje       numeric(6,3) NOT NULL CHECK (puntaje >= 0 AND puntaje <= 100),
  posicion      integer NOT NULL CHECK (posicion > 0),
  explicacion   text NOT NULL,
  citas         jsonb NOT NULL DEFAULT '[]'::jsonb,
  UNIQUE (caso_id, posicion),
  UNIQUE (caso_id, enfermedad_id)
);

-- 13. medicamentos
CREATE TABLE medicamentos (
  id                  integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nombre_comercial    text NOT NULL,
  principio_activo    text NOT NULL,
  registro_sag        text NOT NULL UNIQUE,
  concentracion_mg_ml numeric(10,4) CHECK (concentracion_mg_ml IS NULL OR concentracion_mg_ml > 0),
  condicion_venta     text NOT NULL,
  activo              boolean NOT NULL DEFAULT true
);

-- 14. dosis_referencia
CREATE TABLE dosis_referencia (
  id             integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  medicamento_id integer NOT NULL REFERENCES medicamentos(id) ON DELETE RESTRICT,
  fuente_id      integer NOT NULL REFERENCES fuentes(id) ON DELETE RESTRICT,
  via            text NOT NULL,
  dosis_min      numeric(10,4) NOT NULL CHECK (dosis_min > 0),
  dosis_max      numeric(10,4) NOT NULL CHECK (dosis_max >= dosis_min),
  unidad         text NOT NULL
);

-- 15. calculos_dosis
CREATE TABLE calculos_dosis (
  id                  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  caso_id             uuid NOT NULL REFERENCES casos(id) ON DELETE CASCADE,
  dosis_referencia_id integer NOT NULL REFERENCES dosis_referencia(id) ON DELETE RESTRICT,
  peso_kg             numeric(4,2) NOT NULL CHECK (peso_kg >= 0.1 AND peso_kg <= 15.0),
  resultado_min_mg    numeric(12,4) NOT NULL CHECK (resultado_min_mg > 0),
  resultado_max_mg    numeric(12,4) NOT NULL CHECK (resultado_max_mg >= resultado_min_mg),
  resultado_min_ml    numeric(12,4) CHECK (resultado_min_ml IS NULL OR resultado_min_ml > 0),
  resultado_max_ml    numeric(12,4) CHECK (resultado_max_ml IS NULL OR (resultado_min_ml IS NOT NULL AND resultado_max_ml >= resultado_min_ml)),
  creado_en           timestamptz NOT NULL DEFAULT now()
);

-- 16. chat_mensajes
CREATE TABLE chat_mensajes (
  id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  caso_id      uuid NOT NULL REFERENCES casos(id) ON DELETE CASCADE,
  autor        text NOT NULL CHECK (autor IN ('usuario', 'asistente')),
  contenido    text NOT NULL,
  citas        jsonb NOT NULL DEFAULT '[]'::jsonb,
  sin_respaldo boolean NOT NULL DEFAULT false,
  creado_en    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX idx_chat_mensajes_caso_id ON chat_mensajes (caso_id);

-- 17. auditoria (inmutable)
CREATE TABLE auditoria (
  id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  usuario_id uuid REFERENCES usuarios(id) ON DELETE RESTRICT,
  accion     text NOT NULL,
  entidad    text NOT NULL,
  detalle    jsonb NOT NULL DEFAULT '{}'::jsonb,
  creado_en  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX idx_auditoria_usuario_id ON auditoria (usuario_id);
CREATE INDEX idx_auditoria_detalle_gin ON auditoria USING gin (detalle jsonb_path_ops);

CREATE OR REPLACE FUNCTION impedir_mutacion_auditoria()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'La tabla auditoria es de solo inserción (inmutable)';
END;
$$;

CREATE TRIGGER trg_auditoria_inmutable
  BEFORE UPDATE OR DELETE OR TRUNCATE ON auditoria
  FOR EACH STATEMENT EXECUTE FUNCTION impedir_mutacion_auditoria();

-- 18. cargas_datos
CREATE TABLE cargas_datos (
  id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  usuario_id     uuid NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
  tipo           text NOT NULL CHECK (tipo IN ('sag_csv', 'base_conocimiento')),
  archivo_nombre text NOT NULL,
  hash_sha256    text NOT NULL,
  filas_leidas   integer NOT NULL DEFAULT 0 CHECK (filas_leidas >= 0),
  filas_cargadas integer NOT NULL DEFAULT 0 CHECK (filas_cargadas >= 0),
  filas_error    integer NOT NULL DEFAULT 0 CHECK (filas_error >= 0),
  errores        jsonb NOT NULL DEFAULT '[]'::jsonb,
  estado         text NOT NULL CHECK (estado IN ('validando', 'rechazada', 'completada')),
  creado_en      timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX idx_cargas_datos_hash ON cargas_datos (hash_sha256);

-- Semilla obligatoria de roles fijos
INSERT INTO roles (id, nombre) VALUES
  (1, 'usuario_salud'),
  (2, 'administrador')
ON CONFLICT (id) DO NOTHING;
"""

DOWNGRADE_SQL = """
DROP TABLE IF EXISTS cargas_datos CASCADE;
DROP TRIGGER IF EXISTS trg_auditoria_inmutable ON auditoria;
DROP FUNCTION IF EXISTS impedir_mutacion_auditoria();
DROP TABLE IF EXISTS auditoria CASCADE;
DROP TABLE IF EXISTS chat_mensajes CASCADE;
DROP TABLE IF EXISTS calculos_dosis CASCADE;
DROP TABLE IF EXISTS dosis_referencia CASCADE;
DROP TABLE IF EXISTS medicamentos CASCADE;
DROP TABLE IF EXISTS sugerencias CASCADE;
DROP TABLE IF EXISTS ficha_fragmentos CASCADE;
DROP TABLE IF EXISTS fichas CASCADE;
DROP TABLE IF EXISTS fuentes CASCADE;
DROP TABLE IF EXISTS enfermedad_signos CASCADE;
DROP TABLE IF EXISTS enfermedades CASCADE;
DROP TABLE IF EXISTS caso_signos CASCADE;
DROP TABLE IF EXISTS signos CASCADE;
DROP TABLE IF EXISTS casos CASCADE;
DROP TABLE IF EXISTS pacientes CASCADE;
DROP TRIGGER IF EXISTS trg_usuarios_perfil_rol ON usuarios;
DROP FUNCTION IF EXISTS validar_perfil_rol_usuario();
DROP TABLE IF EXISTS usuarios CASCADE;
DROP TABLE IF EXISTS roles CASCADE;
"""


def upgrade() -> None:
    op.execute(UPGRADE_SQL)


def downgrade() -> None:
    op.execute(DOWNGRADE_SQL)
