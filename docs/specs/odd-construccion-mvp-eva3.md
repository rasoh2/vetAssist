---
title: ODD — Construcción Orgánica del Software MVP VetAssist (EVA 3)
version: 1.0
date_created: 2026-11-25
last_updated: 2026-11-25
owner: Equipo VetAssist (Sebastián Ortega Auriol, Francisco Cárcamo)
tags: [odd, mvp, eva-3, fastapi, react, postgresql16, pgvector, pgcrypto, vetassist]
---

# ODD: Construcción Orgánica del MVP VetAssist (EVA 3 — Entrega 15-12-2026)

Este documento define los **Outcomes Verificables (`ODD-MVP-00` a `ODD-MVP-05`)**, la estructura de repositorio, los contratos de API, la estrategia de entorno liviano para 8 GB de RAM y los insumos externos necesarios para llevar VetAssist desde la documentación aprobada de EVA 2 hasta el **software funcional integrado** de **Evaluación 3 (`15-12-2026`, 30 %)** y **Defensa Final (`17-12-2026`, 35 %)**.

---

## 1. Principios ODD e Invariantes No Negociables

1. **Respeto estricto al stack de EVA 2:** `React` (JavaScript + Vite), `Python 3.12 + FastAPI + Uvicorn + Pydantic v2 + SQLAlchemy 2.x + Alembic`, `PostgreSQL 16` (`JSONB` + `pgvector` 1536d HNSW + `pgcrypto` AES-256), `argon2-cffi`, `PyJWT`, `Caddy 2 (TLS 1.3)` y `Docker Compose` (4 contenedores). Prohibido `passlib`, `python-jose`, `eval/exec/pickle`, `dangerouslySetInnerHTML`, JWT en `localStorage` o servidor SMTP.
2. **Núcleo clínico 100 % determinista (sin LLM):** `MotorReglas` y `CalculadoraDosis` (`decimal.Decimal`, rango `0.1–15.0 kg`) corren en Python puro. Ningún LLM calcula dosis, prescribe ni reemplaza al profesional veterinario.
3. **Aislamiento de IA y privacidad (`RNF03`, Leyes N° 19.628 / N° 21.719):** toda llamada a IA pasa por la interfaz `ProveedorIA` (adaptador principal unificado Google Gemini API según `ADR-001`: `gemini-embedding-001` a `1536` dims + `Gemini 2.5 Flash`, con soporte opcional para OpenAI + `MockProveedorIA` determinista para desarrollo y `pytest`). Ningún dato del tutor (`tutor_nombre`, `tutor_contacto_cifrado`) entra en prompts; el texto libre se sanea con regex antes de salir del backend.
4. **Entorno dual 100 % local (8 GB RAM nativo + Docker 4 contenedores, ver `ADR-002`):**
   - **Desarrollo diario (notebook 8 GB RAM, 100 % local sin nube):** FastAPI local (`uvicorn`) + React local (`vite`) + **PostgreSQL 16 nativo en Windows con `pgvector` y `pgcrypto`** (`~60 MB` RAM).
   - **Despliegue oficial EVA 3:** `docker-compose.yml` completo (`proxy: Caddy 2`, `frontend`, `backend`, `db: pgvector/pgvector:pg16`), con el mismo código (cambia solo `DATABASE_URL` en `.env`), verificado antes del `15-12-2026`.
5. **Progreso incremental verificado:** no pasar de fase sin tests reales ejecutados y aprobados; no inventar cobertura, tiempos `k6` ni validaciones clínicas.

---

## 2. Estructura Objetivo del Repositorio (`VetAssist/`)

```text
VetAssist/
├── .gitignore                      # Bloquea .env, __pycache__, .venv, node_modules, dist, backups
├── .env.example                    # Plantilla de variables sin secretos reales
├── docker-compose.yml              # 4 contenedores: proxy (Caddy 2), frontend, backend, db (pgvector:pg16)
├── caddy/
│   └── Caddyfile                   # TLS 1.3 (:443), HSTS/CSP/nosniff/DENY, proxy /api -> backend:8000 y / -> frontend:80
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml              # Dependencias fijadas + config ruff, mypy, pytest
│   ├── alembic.ini
│   ├── alembic/                    # Migraciones desde entrega_eva2/sql/schema_vetassist_pg16.sql
│   ├── app/
│   │   ├── main.py                 # FastAPI, manejador global de errores con request_id, CORS acotado
│   │   ├── core/                   # config.py, security.py (Argon2id/PyJWT/CSRF/RBAC), pii_filter.py, audit.py
│   │   ├── db/                     # session.py, models.py (18 tablas SQLAlchemy 2.x), seed.py, cli_recover_admin.py
│   │   ├── domain/                 # motor_reglas.py (determinista), calculadora_dosis.py (Decimal), sag_csv.py (SEC-010)
│   │   ├── ai/                     # proveedor_ia.py (interfaces), adapter_openai_gemini.py, adapter_mock.py, servicio_rag.py
│   │   ├── schemas/                # Esquemas Pydantic v2 por módulo
│   │   └── routers/                # health, auth, pacientes, casos, dosis, medicamentos, fichas, admin
│   └── tests/                      # PU-01..03, PF-01..03, PI-01..09, PS-01 (3 usuarios sintéticos)
├── frontend/
│   ├── Dockerfile
│   ├── package.json                # React 18, Vite, React Router, Vitest, ESLint
│   └── src/
│       ├── api/                    # Cliente HTTP fetch con cookies HttpOnly + cabecera X-CSRF-Token
│       ├── context/                # AuthContext (estado de rol sin localStorage JWT)
│       ├── components/             # Layout sidebar RBAC, ClinicalRibbon fijo, Alertas WCAG AA
│       └── pages/                  # P01Login .. P09AdminCatalogos (fiel a entrega_eva2/prototipo/index.html)
├── qa/                             # Scripts k6 (PR-01, PR-02), dataset ~20 preguntas RAG, evidencias reales
├── entrega_eva2/                   # Congelado (no modificar)
├── docs/                           # Especificaciones vivas y libro clínico PDF
└── scripts/                        # sync_jira.py
```

---

## 3. Contratos de API REST (`/api/v1/*`)

| Módulo | Endpoints | Control RBAC / Regla |
|---|---|---|
| Salud | `GET /api/v1/health` | Público (verifica conexión BD y extensiones `vector`/`pgcrypto`) |
| Auth | `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `POST /auth/cambiar-clave`, `GET /auth/me` | `slowapi`, bloqueo 5x, cookies `HttpOnly/Secure/SameSite=Strict`, CSRF, `token_version`, `403` si `debe_cambiar_clave=true` |
| Pacientes | `POST/GET /pacientes`, `GET/PATCH /pacientes/{id}` | Solo `usuario_salud` (dueño); `pgcrypto` AES-256 en `tutor_contacto_cifrado`; Admin → `403` |
| Casos / Signos | `POST/GET /casos`, `GET/PATCH /casos/{id}`, `POST /casos/{id}/signos/extraer`, `POST /casos/{id}/signos` | Dueño (`404` anti-IDOR); Admin → `403/404`; extracción IA requiere confirmación humana (`RF04`) |
| Ranking / RAG | `POST /casos/{id}/sugerencias`, `POST /casos/{id}/chat` | Dueño; `MotorReglas` determinista (`< 3 s`), `ServicioRAG` (`>= 0.75`, validación `fragmento_id`, filtro PII `RNF03`) |
| Dosis / Meds | `POST /dosis/calcular`, `GET /medicamentos` | `usuario_salud` (`Decimal`, `0.1–15.0 kg`, alerta SAG); `GET /medicamentos` también `administrador` |
| Revisión `RF12` | `GET /fichas?estado=en_revision`, `POST /fichas/{id}/validar` | `usuario_salud` valida cuando `usuario.id <> redactor_id` |
| Admin (`P08–P09`) | `GET/PATCH /admin/usuarios`, `POST /admin/usuarios/{id}/desbloquear`, `POST /admin/usuarios/{id}/restablecer-clave`, `POST /admin/cargas/sag-csv`, `GET /admin/cargas`, `POST/GET/PATCH /admin/fichas`, `POST /admin/fichas/{id}/publicar`, `GET /admin/auditoria` | Solo `administrador` (`usuario_salud` → `403`); `SEC-010` en CSV; `publicar` indexa `pgvector` en transacción ACID |

---

## 4. Outcomes Verificables por Fase (`ODD-MVP-00` a `ODD-MVP-05`)

### ODD-MVP-00 — Cimientos, Git, PostgreSQL 16 Real y Alembic (`T07`)
- **Outcome:** Repositorio Git inicializado con `.gitignore` y `.env.example`; `docker-compose.yml` + `caddy/Caddyfile` + `Dockerfile`s listos; migración inicial Alembic aplicando las **18 tablas**, **24 FKs**, 2 `CHECK` en `fichas`, 4 columnas `mg`/`mL` en `calculos_dosis`, índices GIN/HNSW y `trg_auditoria_inmutable` **sobre un PostgreSQL 16 real** (`Neon` o Docker); script `seed.py` creando `admin@vetassist.cl` y `terreno.demo@vetassist.cl` (`Argon2id`) y `GET /api/v1/health` respondiendo `200 OK` con `pgvector=true` y `pgcrypto=true`.
- **Verificación:** `alembic upgrade head` (`exit 0`), prueba SQL real verificando que `UPDATE`/`DELETE` en `auditoria` lanza excepción por `trg_auditoria_inmutable`, y `seed.py` idempotente.

### ODD-MVP-01 — Autenticación, RBAC, Bloqueo 5x y `P01`/`P02`/`P08` (`T08`, `T09`)
- **Outcome:** Login con `argon2-cffi` + `PyJWT` (cookies `HttpOnly`, anti-CSRF, `token_version`), bloqueo tras 5 fallos, desbloqueo + clave temporal única 24 h en `P08` (sin SMTP) con cambio forzado en `P02`, comando CLI `cli_recover_admin.py`, y segregación estricta (`401`/`403`/`404`). Frontend React operando `P01`, `P02` y `P08` contra la API real.
- **Verificación:** `pytest` aprobando `PI-04`, `PI-05`, `PI-07`, `PI-08` y `AC-SEG-001..006, 010, 011` con 3 usuarios sintéticos.

### ODD-MVP-02 — Pacientes `pgcrypto`, Triage y Anamnesis `P03`/`P04`/`P05` (`T09`, `T10`)
- **Outcome:** Alta/consulta de pacientes cifrando `tutor_contacto_cifrado` con `pgp_sym_encrypt(..., 'cipher-algo=aes256')` en PostgreSQL 16 real, registro de casos Emergencia (`P05-A`) y Consulta (`P05-B`), filtro regex PII (`RNF03`) y extracción asistida `RF04` con chips obligatorios de confirmación en React.
- **Verificación:** `pytest` aprobando `PI-09` (verificando en BD que el contacto está cifrado en `BYTEA` y `0` PII llega al mock de `ProveedorIA`) y `PF-02`.

### ODD-MVP-03 — Fichas Felinas Reales, Revisión `RF12`, `pgvector` y `MotorReglas` `P06` (`T11`, `T13`)
- **Outcome:** Set inicial de **5 a 8 fichas clínicas felinas reales** extraídas con páginas exactas de *Muñoz Rascón et al. (2015)* (ej.: Obstrucción Uretral FLUTD, FIC, Urolitiasis, Complejo Respiratorio Felino, ERC, Panleucopenia felina), flujo completo `borrador → en_revision → validada en P03 (revisor <> redactor) → publicada + embeddings 1536d en P09`, `MotorReglas` 100 % determinista en Python y vista `P06` conectada con citas y rótulo fijo `"Sugerencia Clínica"`.
- **Verificación:** `pytest` aprobando `PU-01` (determinismo estricto), `PI-01` (rechazo BD de auto-aprobación), `PI-02` (solo fichas `publicada` y modelo activo) y `PF-01`.

### ODD-MVP-04 — `ServicioRAG`, `CalculadoraDosis` `Decimal`, CSV SAG `SEC-010` y `P07`/`P09` (`T14`, `T19`, `T15`)
- **Outcome:** `ServicioRAG` con búsqueda coseno `pgvector` (`>= 0.75`), negación controlada sin llamar al LLM bajo umbral y verificación backend de `fragmento_id`; `CalculadoraDosis` en `decimal.Decimal` (`0.1–15.0 kg`, `mg` y `mL`, sin IA) persistiendo en `calculos_dosis`; carga CSV SAG en `P09` con regla `SEC-010` (`<= 5 MB`, UTF-8, rechazo `=,+,-,@,\t,\r`, SHA-256 en `cargas_datos`, `UPSERT` por `registro_sag`) y bitácora inmutable en `P09`.
- **Verificación:** `pytest` aprobando `PU-02`, `PU-03`, `PI-03`, `PI-06` y `PF-03`.

### ODD-MVP-05 — Suite QA Formal, Auditoría de Seguridad y Code Freeze (`T16`, `T12` — `10–15 dic`)
- **Outcome:** Evidencia real y reproducible de `pytest --cov` (`>= 80 %` en `app/domain`), `vitest`, `ruff`, `mypy`, `bandit`, `eslint`, `pip-audit`, `npm audit`, `gitleaks`, pruebas de carga `k6` (`PR-01 p95 < 3 s`, `PR-02 p95 < 10 s`, `0 % 500`), `OWASP ZAP Baseline` (`PS-01`, `0` High/Critical), evaluación de `~20` preguntas RAG sobre *Muñoz Rascón et al. (2015)*, verificación `docker compose up --build` (4 contenedores) y prueba `PU-UX` con 2–3 pares.

---

## 5. Variables de Entorno (`.env`) y Servicios Externos Requeridos

| Variable `.env` | Proveedor / Origen | ¿Obligatoria hoy? | Costo / Plan | Para qué se usa |
|---|---|---|---|---|
| `DATABASE_URL` | **PostgreSQL 16 local nativo** (`localhost:5432`) o Docker `db:5432` | **Sí (Fase 0)** | `$0` (100 % local, `~60 MB` RAM) | Ejecutar Alembic, las 18 tablas reales, `pgvector`, `pgcrypto` y pruebas `pytest` |
| `JWT_SECRET_KEY` | Generada localmente (`python -c "import secrets; print(secrets.token_hex(32))"`) | **Sí (Fase 0)** | `$0` (local) | Firma HS256 de cookies JWT (`PyJWT`) |
| `PGCRYPTO_KEY` | Generada localmente (`secrets.token_hex(32)`) | **Sí (Fase 0)** | `$0` (local) | Cifrado AES-256 de `pacientes.tutor_contacto_cifrado` |
| `SEED_ADMIN_PASSWORD` / `SEED_DEMO_PASSWORD` | Definidas localmente (`>= 12` chars) | **Sí (Fase 0)** | `$0` (local) | Contraseñas iniciales de las 2 cuentas `seed` (hasheadas con Argon2id) |
| `AI_PROVIDER_MODE` | `mock` o `gemini` (opcional `openai_gemini`) | **Sí (`mock` al partir)** | `$0` | Permite desarrollar y correr `pytest` offline; pasa a `gemini` con la API key real |
| `GEMINI_API_KEY` | **Google AI Studio** (`https://aistudio.google.com/apikey`) | **Para Fase 3 (`gemini`)** | Capa gratuita sin tarjeta (`ADR-001`) | Embeddings `1536` dims (`gemini-embedding-001`) + redacción citada RAG (`Gemini 2.5 Flash`, temp `<= 0.2`) |
| `OPENAI_API_KEY` | **OpenAI Platform** (opcional) | **Opcional (`ADR-001`)** | Prepago | Solo si se activa modo `openai_gemini` (`text-embedding-3-small`) |

> [!NOTE]
> **Alternativa `0 USD` en embeddings si no tienen tarjeta para OpenAI:** Google Gemini también ofrece embeddings (`gemini-embedding-001` con `output_dimensionality=1536`, compatible con `vector(1536)` en `pgvector` y capa gratuita en Google AI Studio). Gracias al patrón `Adapter` (`ProveedorIA`), cambiar el proveedor de embeddings no toca ni una tabla ni el dominio — solo requeriría que el equipo autorice ese ajuste y dejarlo documentado como trazabilidad en EVA 3.
