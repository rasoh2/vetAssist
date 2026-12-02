---
title: Modelo y administración de base de datos de VetAssist (diseño)
version: 1.1
date_created: 2026-11-16
last_updated: 2026-11-21
owner: Equipo VetAssist (Sebastián Ortega Auriol, Francisco Cárcamo)
tags: [data, postgresql, pgvector, pgcrypto, er, vetassist, sumativa-2]
---

# Introducción

Diseño del modelo de datos híbrido de VetAssist en **PostgreSQL 16**: esquema relacional normalizado (18 tablas exactas) más datos semi-estructurados (`JSONB` con índices `GIN`), búsqueda vectorial (`pgvector` HNSW de `1536` dimensiones) y cifrado simétrico AES-256 (`pgcrypto`) para el contacto del tutor bajo las Leyes N° 19.628 y N° 21.719. Diseño cerrado en el Sprint 2 (`05-11` al `18-11-2026`), previo a las migraciones Alembic planificadas para el Sprint 3 (`19-11` al `02-12-2026`).

## 1. Purpose & Scope

- Definir las **18 entidades exactas**, atributos, PK/FK, políticas `ON DELETE`, restricciones `CHECK`/`UNIQUE` e integridad referencial (rúbrica `2.1.4.8`).
- Mostrar el uso integrado de datos estructurados, documentos `JSONB` y vectores `pgvector` con ejemplos funcionales (`2.1.4.9`).
- Definir estrategias de integración, consultas híbridas y sincronización de datos.
- **Privacidad por diseño (Ley N° 19.628 y Ley N° 21.719):** en la tabla `pacientes` se almacenan únicamente los datos mínimos del responsable en terreno (`tutor_nombre text NOT NULL` protegido por RBAC/TLS y `tutor_contacto_cifrado bytea NOT NULL` cifrado en columna con `pgcrypto` `pgp_sym_encrypt` AES-256). El `administrador` no accede a `pacientes` ni `casos` (`HTTP 403/404`), y **ningún dato del tutor se envía jamás a la API externa de IA** (`RNF03`).
- La app es autogestionada desde su interfaz web con **2 cuentas precargadas (`seed`)** para el MVP (`1 administrador` + `1 cuenta demo usuario_salud`), sin autorregistro ni servidor SMTP.

## 2. Definitions

| Término | Definición |
|---|---|
| PK / FK | Clave primaria / clave foránea |
| JSONB | Tipo JSON binario de PostgreSQL, indexable con GIN |
| Embedding | Vector numérico de `1536` dimensiones generado por `OpenAI text-embedding-3-small` |
| HNSW | Índice aproximado de vecinos más cercanos de `pgvector` por similitud coseno |
| pgcrypto | Extensión criptográfica de PostgreSQL para cifrado simétrico AES-256 (`pgp_sym_encrypt`) |
| Ficha | Texto clínico propio redactado a partir de *Muñoz Rascón et al. (2015)* con cita (fuente y página) |

## 3. Requirements, Constraints & Guidelines

- **REQ-DAT-001:** toda FK declara su política `ON DELETE`; por defecto `RESTRICT`.
- **REQ-DAT-002:** cada sugerencia guarda la versión inmutable de ficha usada (RNF07).
- **REQ-DAT-003:** toda ficha `publicada` tiene fuente, página, redactor y revisor, con `revisor_id <> redactor_id` exigido mediante `CHECK` en PostgreSQL (RF12).
- **REQ-DAT-004:** cada embedding guarda el identificador exacto del modelo que lo generó (`embedding_modelo = 'text-embedding-3-small'`).
- **REQ-DAT-005:** la tabla `auditoria` es estrictamente inmutable (`REVOKE` + trigger `BEFORE UPDATE OR DELETE OR TRUNCATE`, RNF07).
- **REQ-DAT-006:** migraciones versionadas en Alembic (RNF06).
- **SEC-DAT-001:** contraseñas solo como hash `Argon2id` con sal (`password_hash`); los secretos y la clave de cifrado `pgcrypto` viven en variables de entorno, nunca en BD ni en Git.
- **SEC-DAT-002:** los datos personales del tutor se limitan estrictamente a `pacientes` (`tutor_nombre text` y `tutor_contacto_cifrado bytea` cifrado con `pgcrypto` AES-256 bajo Ley N° 19.628 y Ley N° 21.719); el administrador recibe `403/404` ante cualquier consulta clínica y la capa de integración excluye estructuralmente ambos campos y sanea el texto libre por regex antes de invocar la API de IA (`RNF03`).
- **CON-DAT-001:** la dimensión `vector(1536)` corresponde al modelo confirmado **OpenAI `text-embedding-3-small`**. Si se actualiza el modelo en el futuro, la columna `embedding_modelo` obliga a reindexar sin mezclar vectores incompatibles.
- **CON-DAT-002:** el contenido del libro confirmado —*Muñoz Rascón, P., Morgaz Rodríguez, J., y Galán Rodríguez, A. (2015). Manual clínico del perro y el gato (2.ª ed., secciones felinas). Elsevier España*— no se copia literalmente; solo se almacenan fichas redactadas por el equipo con cita editorial exacta.
- **GUD-DAT-001:** nombres de tablas en español, `snake_case`, en plural.
- **GUD-DAT-002:** los usuarios no se borran físicamente (`activo = false`).

## 4. Interfaces & Data Contracts

### 4.1 Diagrama Entidad-Relación (18 tablas)

```mermaid
erDiagram
    roles ||--o{ usuarios : "asigna"
    usuarios |o--o{ usuarios : "crea"
    usuarios ||--o{ casos : "atiende"
    usuarios ||--o{ pacientes : "registra"
    usuarios ||--o{ fichas : "redacta"
    usuarios |o--o{ fichas : "revisa"
    pacientes |o--o{ casos : "tiene"
    casos ||--o{ caso_signos : "registra"
    signos ||--o{ caso_signos : "se observa en"
    signos ||--o{ enfermedad_signos : "describe"
    enfermedades ||--o{ enfermedad_signos : "se asocia"
    enfermedades ||--o{ fichas : "documenta"
    fuentes ||--o{ fichas : "respalda"
    fichas ||--o{ ficha_fragmentos : "se divide en"
    casos ||--o{ sugerencias : "genera"
    fichas ||--o{ sugerencias : "version usada"
    enfermedades ||--o{ sugerencias : "propone"
    medicamentos ||--o{ dosis_referencia : "tiene"
    fuentes ||--o{ dosis_referencia : "respalda"
    dosis_referencia ||--o{ calculos_dosis : "se aplica"
    casos ||--o{ calculos_dosis : "incluye"
    casos ||--o{ chat_mensajes : "contiene"
    usuarios |o--o{ auditoria : "genera"
    usuarios ||--o{ cargas_datos : "realiza"

    roles {
        smallint id PK
        text nombre
    }
    usuarios {
        uuid id PK
        text email
        text nombre
        text password_hash
        smallint rol_id FK
        text perfil_clinico
        boolean activo
        boolean debe_cambiar_clave
        timestamptz clave_temporal_expira_en
        int intentos_fallidos
        timestamptz bloqueado_hasta
        boolean bloqueada
        int token_version
        uuid creado_por FK
        timestamptz creado_en
    }
    pacientes {
        uuid id PK
        text nombre
        text sexo
        date fecha_nacimiento_aprox
        boolean esterilizado
        text tutor_nombre
        bytea tutor_contacto_cifrado
        uuid creado_por FK
        timestamptz creado_en
    }
    casos {
        uuid id PK
        uuid paciente_id FK
        uuid usuario_id FK
        text tipo
        text estado
        numeric peso_kg
        text texto_libre
        jsonb anamnesis
        timestamptz creado_en
    }
    signos {
        int id PK
        text codigo
        text nombre
        text sistema
    }
    caso_signos {
        uuid caso_id PK
        int signo_id PK
        text valor
        text origen
    }
    enfermedades {
        int id PK
        text codigo
        text nombre
        boolean es_emergencia
    }
    enfermedad_signos {
        int enfermedad_id PK
        int signo_id PK
        numeric peso_regla
    }
    fuentes {
        int id PK
        text titulo
        text autor
        text edicion
        text tipo
    }
    fichas {
        int id PK
        int enfermedad_id FK
        int version
        text contenido
        int fuente_id FK
        text pagina
        text estado
        uuid redactor_id FK
        uuid revisor_id FK
        timestamptz creado_en
    }
    ficha_fragmentos {
        bigint id PK
        int ficha_id FK
        int orden
        text texto
        vector embedding
        text embedding_modelo
    }
    sugerencias {
        bigint id PK
        uuid caso_id FK
        int enfermedad_id FK
        int ficha_id FK
        numeric puntaje
        int posicion
        text explicacion
        jsonb citas
    }
    medicamentos {
        int id PK
        text nombre_comercial
        text principio_activo
        text registro_sag
        numeric concentracion_mg_ml
        text condicion_venta
        boolean activo
    }
    dosis_referencia {
        int id PK
        int medicamento_id FK
        int fuente_id FK
        text via
        numeric dosis_min
        numeric dosis_max
        text unidad
    }
    calculos_dosis {
        bigint id PK
        uuid caso_id FK
        int dosis_referencia_id FK
        numeric peso_kg
        numeric resultado_min_mg
        numeric resultado_max_mg
        numeric resultado_min_ml
        numeric resultado_max_ml
        timestamptz creado_en
    }
    chat_mensajes {
        bigint id PK
        uuid caso_id FK
        text autor
        text contenido
        jsonb citas
        boolean sin_respaldo
        timestamptz creado_en
    }
    auditoria {
        bigint id PK
        uuid usuario_id FK
        text accion
        text entidad
        jsonb detalle
        timestamptz creado_en
    }
    cargas_datos {
        bigint id PK
        uuid usuario_id FK
        text tipo
        text archivo_nombre
        text hash_sha256
        int filas_leidas
        int filas_cargadas
        int filas_error
        jsonb errores
        text estado
        timestamptz creado_en
    }
```

> [!NOTE]
> `caso_signos` y `enfermedad_signos` tienen clave primaria compuesta; Mermaid ER marca ambas columnas participantes con `PK`.

### 4.2 Diccionario de entidades y reglas de integridad (18 tablas)

| # | Entidad | PK | FK (acción al borrar) | Restricciones clave |
|---:|---|---|---|---|
| 1 | `roles` | `id` (`smallint`) | - | `UNIQUE(nombre)`; `CHECK (nombre IN ('usuario_salud','administrador'))` (`1 = usuario_salud`, `2 = administrador`) |
| 2 | `usuarios` | `id` (`uuid`) | `rol_id` → roles (`RESTRICT`); `creado_por` → usuarios (`SET NULL`) | MVP inicia con **2 cuentas precargadas (`seed`)**: `1 administrador` y `1 cuenta demo usuario_salud` (escalable en futuras clínicas). `email` único; integridad de perfil (`perfil_clinico IN ('veterinario','enfermero')` si `rol_id = 1`, `NULL` si `rol_id = 2`) validada por `CHECK` sobre `rol_id` fijo o trigger `BEFORE INSERT OR UPDATE` (el perfil **no cambia permisos**, solo se registra en `auditoria`); `password_hash` NOT NULL (`Argon2id`; guarda también el hash de clave temporal restablecida en `P08` sin SMTP); `token_version int NOT NULL DEFAULT 0` para invalidar *refresh tokens* al cerrar sesión; `bloqueada = true` tras 5 fallos hasta desbloqueo admin |
| 3 | `pacientes` | `id` (`uuid`) | `creado_por` → usuarios (`RESTRICT`) | Especie siempre felino; `sexo` IN (`macho`,`hembra`,`desconocido`); `tutor_nombre text NOT NULL` (protegido por RBAC/TLS); `tutor_contacto_cifrado bytea NOT NULL` (cifrado en columna con `pgcrypto` `pgp_sym_encrypt` AES-256 bajo Ley N° 19.628 / N° 21.719); excluidos de toda llamada a IA (`RNF03`) |
| 4 | `casos` | `id` (`uuid`) | `paciente_id` → pacientes (`RESTRICT`, nullable en emergencias críticas); `usuario_id` → usuarios (`RESTRICT`) | `tipo` IN (`emergencia`,`consulta`); `estado` IN (`abierto`,`con_sugerencias`,`cerrado`); `CHECK (peso_kg >= 0.1 AND peso_kg <= 15.0)`; índice `GIN` sobre `anamnesis jsonb` |
| 5 | `signos` | `id` (`int`) | - | `codigo` único |
| 6 | `caso_signos` | (`caso_id`,`signo_id`) | `caso_id` → casos (`CASCADE`); `signo_id` → signos (`RESTRICT`) | `origen` IN (`guiado`,`ia_confirmado`) |
| 7 | `enfermedades` | `id` (`int`) | - | `codigo` único |
| 8 | `enfermedad_signos` | (`enfermedad_id`,`signo_id`) | `enfermedad_id`, `signo_id` (`RESTRICT`) | `CHECK (peso_regla > 0 AND peso_regla <= 1)`; base del `MotorReglas` determinista |
| 9 | `fuentes` | `id` (`int`) | - | `tipo` IN (`libro`,`articulo`,`registro_sag`) |
| 10 | `fichas` | `id` (`int`) | `enfermedad_id` (`RESTRICT`); `fuente_id` (`RESTRICT`); `redactor_id` y `revisor_id` → usuarios (`RESTRICT`) | `UNIQUE(enfermedad_id, version)`; `estado` IN (`borrador`,`en_revision`,`publicada`,`archivada`); `CHECK (revisor_id IS NULL OR revisor_id <> redactor_id)`; `CHECK (estado <> 'publicada' OR revisor_id IS NOT NULL)`; índice único parcial `uq_fichas_una_publicada` `WHERE estado = 'publicada'`; `pagina` NOT NULL |
| 11 | `ficha_fragmentos` | `id` (`bigint`) | `ficha_id` → fichas (`CASCADE`) | `UNIQUE(ficha_id, orden)`; `embedding vector(1536)` NOT NULL; índice `idx_fragmentos_embedding_hnsw` (`hnsw` `vector_cosine_ops`) |
| 12 | `sugerencias` | `id` (`bigint`) | `caso_id` (`CASCADE`); `enfermedad_id` (`RESTRICT`); `ficha_id` (`RESTRICT`) | `UNIQUE(caso_id, posicion)`; `UNIQUE(caso_id, enfermedad_id)`; `puntaje numeric(6,3) CHECK (puntaje >= 0 AND puntaje <= 100)` |
| 13 | `medicamentos` | `id` (`int`) | - | `registro_sag` único; `concentracion_mg_ml numeric(10,4) CHECK (> 0)`; `condicion_venta` según listas oficiales SAG; `activo boolean NOT NULL DEFAULT true` (desactivación lógica) |
| 14 | `dosis_referencia` | `id` (`int`) | `medicamento_id` (`RESTRICT`); `fuente_id` (`RESTRICT`) | `via` text NOT NULL; `dosis_min`, `dosis_max numeric(10,4)`; `CHECK (dosis_min > 0 AND dosis_min <= dosis_max)`; `unidad` NOT NULL |
| 15 | `calculos_dosis` | `id` (`bigint`) | `caso_id` (`CASCADE`); `dosis_referencia_id` (`RESTRICT`) | `CHECK (peso_kg >= 0.1 AND peso_kg <= 15.0)`; `resultado_min_mg`, `resultado_max_mg`, `resultado_min_ml`, `resultado_max_ml numeric(12,4)` en aritmética `Decimal` |
| 16 | `chat_mensajes` | `id` (`bigint`) | `caso_id` (`CASCADE`) | `autor` IN (`usuario`,`asistente`); `citas jsonb`, `sin_respaldo boolean` |
| 17 | `auditoria` | `id` (`bigint`) | `usuario_id` → usuarios (`RESTRICT`) | Inmutable: trigger `BEFORE UPDATE OR DELETE OR TRUNCATE` + `REVOKE UPDATE, DELETE, TRUNCATE` (sentencia comentada en el DDL base para ejecutarse al crear el rol aplicativo `vetassist_app` en Sprint 3; `ON DELETE RESTRICT` evita conflicto con la inmutabilidad); índice `GIN` sobre `detalle jsonb`; registra `perfil_clinico` y `request_id` |
| 18 | `cargas_datos` | `id` (`bigint`) | `usuario_id` → usuarios (`RESTRICT`) | `tipo` IN (`sag_csv`,`base_conocimiento`); `estado` IN (`validando`,`rechazada`,`completada`); índice sobre `hash_sha256`; contadores `>= 0` |

### 4.3 Ejemplo de DDL de diseño para PostgreSQL 16 (validado estructuralmente; pendiente ejecución en PG16 real en Sprint 3 — DDL completo en `entrega_eva2/sql/schema_vetassist_pg16.sql`)

```sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Cifrado simétrico AES-256 para contacto del tutor (Ley N° 19.628 / Ley N° 21.719)
CREATE TABLE pacientes (
  id                     uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  nombre                 text NOT NULL,
  sexo                   text NOT NULL CHECK (sexo IN ('macho','hembra','desconocido')),
  fecha_nacimiento_aprox date,
  esterilizado           boolean NOT NULL DEFAULT false,
  tutor_nombre           text NOT NULL,
  tutor_contacto_cifrado bytea NOT NULL, -- pgp_sym_encrypt(:contacto, :llave_aes256, 'cipher-algo=aes256')
  creado_por             uuid NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
  creado_en              timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX idx_pacientes_creado_por ON pacientes (creado_por);

-- Fichas bibliográficas versionadas con revisión cruzada obligatoria (RF12)
CREATE TABLE fichas (
  id            integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  enfermedad_id integer NOT NULL REFERENCES enfermedades(id) ON DELETE RESTRICT,
  version       integer NOT NULL CHECK (version > 0),
  contenido     text NOT NULL,
  fuente_id     integer NOT NULL REFERENCES fuentes(id) ON DELETE RESTRICT,
  pagina        text NOT NULL,
  estado        text NOT NULL CHECK (estado IN ('borrador','en_revision','publicada','archivada')),
  redactor_id   uuid NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
  revisor_id    uuid REFERENCES usuarios(id) ON DELETE RESTRICT,
  creado_en     timestamptz NOT NULL DEFAULT now(),
  UNIQUE (enfermedad_id, version),
  CHECK (revisor_id IS NULL OR revisor_id <> redactor_id),
  CHECK (estado <> 'publicada' OR revisor_id IS NOT NULL)
);
CREATE UNIQUE INDEX uq_fichas_una_publicada
  ON fichas (enfermedad_id) WHERE estado = 'publicada';

-- Fragmentos vectoriales (1536 dims, OpenAI text-embedding-3-small) con índice HNSW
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

-- Índices GIN para consultas sobre documentos semi-estructurados JSONB
CREATE INDEX idx_casos_anamnesis_gin ON casos USING gin (anamnesis jsonb_path_ops);
CREATE INDEX idx_auditoria_detalle_gin ON auditoria USING gin (detalle jsonb_path_ops);

-- Inmutabilidad estricta en auditoria (RNF07): bloquea UPDATE, DELETE y TRUNCATE
CREATE OR REPLACE FUNCTION impedir_mutacion_auditoria()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'La tabla auditoria es de solo inserción (inmutable)';
END;
$$;
CREATE TRIGGER trg_auditoria_inmutable
  BEFORE UPDATE OR DELETE OR TRUNCATE ON auditoria
  FOR EACH STATEMENT EXECUTE FUNCTION impedir_mutacion_auditoria();
```

> [!NOTE]
> Como PostgreSQL prohíbe subconsultas dentro de cláusulas `CHECK`, la regla que vincula `usuarios.rol_id` con `perfil_clinico` (`veterinario`/`enfermero` obligatorio para `usuario_salud` y `NULL` para `administrador`) se implementa mediante `CHECK ((rol_id = 1 AND perfil_clinico IN ('veterinario','enfermero')) OR (rol_id = 2 AND perfil_clinico IS NULL))` aprovechando los IDs fijos del catálogo `roles`, reforzada con un trigger `BEFORE INSERT OR UPDATE`.

### 4.4 Datos estructurados y no estructurados (con ejemplos)

| Tipo | Dónde vive | Ejemplo |
|---|---|---|
| **Estructurado** | Tablas relacionales (`usuarios`, `pacientes`, `casos`, `signos`, `enfermedades`, `medicamentos`, `dosis_referencia`) | Fila de `casos`: `tipo='emergencia'`, `peso_kg=4.2` |
| **Cifrado de columna** | `pacientes.tutor_contacto_cifrado` (`bytea`) | `pgp_sym_encrypt('+56987654321', :llave_aes256, 'cipher-algo=aes256')` |
| **Semi-estructurado (JSONB)** | `casos.anamnesis`, `sugerencias.citas`, `chat_mensajes.citas`, `auditoria.detalle`, `cargas_datos.errores` | Ver documentos JSON abajo |
| **No estructurado (texto)** | `fichas.contenido`, `casos.texto_libre`, `chat_mensajes.contenido` | Texto libre: `"gato macho, disuria y estranguria hace 24 h"` |
| **Vectorial (`pgvector`)** | `ficha_fragmentos.embedding` (`vector(1536)`) | Vector normalizado de 1536 dimensiones (`text-embedding-3-small`) |

Ejemplo de `casos.anamnesis` (JSONB):

```json
{
  "estado_conciencia": "alerta",
  "frecuencia_respiratoria_rpm": 48,
  "tiempo_evolucion_horas": 24,
  "respuestas": { "vomitos": true, "apetito": "disminuido" }
}
```

Ejemplo de `sugerencias.citas` (JSONB vinculado por IDs verificados en backend):

```json
[
  { "ficha_id": 12, "ficha_version": 2, "fuente_id": 1, "pagina": "pp. 164-168", "fragmento_id": 340 }
]
```

> [!NOTE]
> La relación entre los identificadores dentro de `JSONB` y las tablas `fichas`/`fuentes`/`ficha_fragmentos` la valida explícitamente el backend contra los fragmentos recuperados en la transacción actual, rechazando cualquier `fragmento_id` alucinado por el LLM.

### 4.5 Integración, consultas integradas y sincronización

- **Consulta integrada (reglas + vectorial + modelo activo):** primero `MotorReglas` obtiene las enfermedades candidatas desde `enfermedad_signos`; luego se ejecuta una consulta híbrida filtrando únicamente fichas `publicada` del modelo de embeddings activo:

```sql
SELECT fr.id, fr.texto, f.id AS ficha_id, f.version, f.pagina,
       1 - (fr.embedding <=> :consulta_vec) AS similitud
FROM ficha_fragmentos fr
JOIN fichas f ON f.id = fr.ficha_id
WHERE f.estado = 'publicada'
  AND fr.embedding_modelo = :modelo_activo
  AND f.enfermedad_id = ANY(:enfermedades_ids)
ORDER BY fr.embedding <=> :consulta_vec
LIMIT 5;
```

- **Sincronización ficha → embeddings:** al publicar una ficha validada (`revisor_id <> redactor_id`), la versión publicada previa de esa misma enfermedad pasa a `archivada` (respetando `uq_fichas_una_publicada`) y en la misma transacción se generan fragmentos y embeddings; si la API de OpenAI falla, se hace *rollback* y la ficha permanece en `en_revision`.
- **Cambio de modelo de embeddings:** cualquier reindexación exige generar todos los vectores bajo el nuevo `embedding_modelo` antes de conmutar `:modelo_activo`.
- **Medicamentos del SAG (confirmado: carga manual por CSV):** el administrador sube el CSV en `P09`; FastAPI valida extensión `.csv`, UTF-8, tamaño `<= 5 MB` y columnas esperadas (`SEC-010`), rechaza filas con fórmulas (`=`, `+`, `-`, `@`, `\t`, `\r` tras `lstrip()`) dejándolas en `cargas_datos.errores`, ejecuta `UPSERT` por `registro_sag` y desactiva (`activo = false`) los fármacos ausentes sin borrar históricos de `calculos_dosis`.
- **Consistencia de versiones:** `sugerencias.ficha_id` fija la versión exacta usada en el momento del diagnóstico (`ON DELETE RESTRICT`).
- **Respaldo:** volcado diario cifrado de PostgreSQL (`pg_dump` + GPG/AES-256).

## 5. Acceptance Criteria

- **AC-DAT-001:** Given una ficha en borrador/revisión, When se intenta pasar a `publicada` sin revisor o con `revisor_id = redactor_id`, Then PostgreSQL rechaza el `UPDATE` mediante restricción `CHECK`.
- **AC-DAT-002:** Given un caso con sugerencias registradas, When se intenta borrar la ficha referenciada, Then PostgreSQL lo rechaza por `ON DELETE RESTRICT`.
- **AC-DAT-003:** Given una ficha `publicada` y otra en `borrador`/`en_revision`, When `ServicioRAG` ejecuta la búsqueda por similitud coseno, Then solo devuelve fragmentos de fichas `publicada` con `embedding_modelo` coincidente.
- **AC-DAT-004:** Given un `peso_kg < 0.1` o `> 15.0`, When se intenta guardar un caso o un cálculo de dosis, Then PostgreSQL lo rechaza por restricción `CHECK`.
- **AC-DAT-005:** Given un registro insertado en `pacientes` con datos del tutor, When se consulta `tutor_contacto_cifrado` directamente en PostgreSQL y se inspecciona el payload saliente hacia `ProveedorIA`, Then el contacto se almacena cifrado en `bytea` (`pgcrypto` AES-256) y ningún dato del tutor (`tutor_nombre` ni contacto) aparece en la llamada a la API externa de IA (`Ley N° 21.719`, `RNF03`).
- **AC-DAT-006:** Given un CSV del SAG válido subido por el administrador, When se procesa (`SEC-010`), Then hace `UPSERT` por `registro_sag` y deja métricas e historial en `cargas_datos`.
- **AC-DAT-007:** Given la cuenta clínica tras 5 intentos fallidos de login, When se consulta `usuarios`, Then `bloqueada` es `true` hasta que el administrador ejecute `/admin/usuarios/{id}/desbloquear`.

## 6. Test Automation Strategy

Pruebas de integración sobre `pgvector/pgvector:pg16` en contenedor Docker verificando migraciones Alembic desde cero, restricciones `CHECK`/`FK`/`UNIQUE`, triggers de inmutabilidad en `auditoria`, cifrado/descifrado `pgcrypto` en `pacientes`, y consultas vectoriales HNSW (ver `spec-process-vetassist-plan-pruebas.md`).

## 7. Rationale & Context

- Unificar el almacenamiento relacional, documental (`JSONB`) y vectorial (`pgvector`) en PostgreSQL 16 elimina la sincronización entre múltiples motores y garantiza consistencia ACID.
- Almacenar únicamente los datos mínimos del tutor (`tutor_nombre`, `tutor_contacto_cifrado`) en `pacientes`, cifrar el contacto en columna con `pgcrypto` AES-256, bloquear su acceso al administrador (`HTTP 403/404`) y excluirlos de toda llamada a IA (`RNF03`) cumple de forma verificable con las Leyes N° 19.628 y N° 21.719 sin sacrificar el contacto del responsable en terreno.

## 8. Dependencies & External Integrations

PostgreSQL 16 (`pgvector/pgvector:pg16`) con extensiones `vector` y `pgcrypto`; API de embeddings confirmada (**OpenAI `text-embedding-3-small`, 1536 dims**); archivo CSV oficial de medicamentos del SAG cargado manualmente; libro de referencia confirmado: *Muñoz Rascón, P., Morgaz Rodríguez, J., y Galán Rodríguez, A. (2015). Manual clínico del perro y el gato (2.ª ed., secciones felinas). Elsevier España*.

## 9. Examples & Edge Cases

- Emergencia sin ficha previa del gato: `casos.paciente_id` permite `NULL` mientras se estabiliza al paciente (`RF02`).
- Dos intentos simultáneos de crear la misma versión de ficha: `UNIQUE(enfermedad_id, version)` + `uq_fichas_una_publicada` previenen duplicados.
- Texto libre clínico con datos personales digitados por error (teléfono, RUT, correo): se sanea por regex antes de invocar `ProveedorIA`.
- Medicamento retirado del registro del SAG: pasa a `activo = false` conservando intactos los cálculos históricos en `calculos_dosis`.
- CSV del SAG con celdas maliciosas (`=CMD`, `+`, `-`, `@`, `\t`, `\r`): las filas inválidas se rechazan y registran en `cargas_datos.errores`; un archivo repetido (`hash_sha256` idéntico) alerta antes de reprocesar.

## 10. Validation Criteria

- Las **18 tablas exactas** coinciden en nombre, columnas y relaciones entre `spec-data-vetassist-modelo.md`, `diag-05-modelo-datos-der` y el diccionario del informe Word.
- Toda FK declara `ON DELETE`, todo DDL es válido sintácticamente en PostgreSQL 16 y todas las reglas de `pgcrypto` (Ley N° 21.719) están cubiertas.

## 11. Related Specifications

- `spec-architecture-vetassist.md`
- `spec-design-vetassist-seguridad.md`
- `spec-process-vetassist-plan-pruebas.md`
