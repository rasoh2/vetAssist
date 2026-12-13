# Manual Técnico y de Usuario — VetAssist (MVP EVA 3)

---

## Parte I — Manual Técnico (Instalación, Operación y Seguridad)

### 1. Stack Tecnológico
- **Frontend:** React 18 + Vite 5 + React Router 6 + CSS modular (`tokens.css`, WCAG 2.1 AA, responsive `<= 412 px`).
- **Backend:** Python 3.12 + FastAPI + Uvicorn + Pydantic v2 + SQLAlchemy 2.x (`psycopg` v3) + Alembic + `argon2-cffi` + `PyJWT` + `slowapi`.
- **Base de Datos:** PostgreSQL 16 (`18` tablas, `24` FKs, `JSONB` GIN, `pgvector` HNSW `1536d`, `pgcrypto` AES-256).
- **IA Externa (`ProveedorIA` — `ADR-001`):** Google Gemini API (`gemini-embedding-001` a `1536` dims + `gemini-flash-lite-latest` con fallback automático), aislada del núcleo clínico determinista (`MotorReglas` y `CalculadoraDosis` en `decimal.Decimal`).

### 2. Requisitos Previos e Instalación Local (Windows / Linux / macOS)
1. Instalar **Python 3.12+**, **Node.js 20+** y **PostgreSQL 16** con extensión `pgvector` y `pgcrypto`.
2. Clonar el repositorio y preparar variables de entorno:
   ```powershell
   git clone https://github.com/rasoh2/vetAssist.git
   cd vetAssist
   Copy-Item .env.example .env
   ```
   Completar en `.env` las claves locales (`DATABASE_URL`, `JWT_SECRET_KEY`, `PGCRYPTO_KEY`, `SEED_ADMIN_PASSWORD`, `SEED_DEMO_PASSWORD`, `GEMINI_API_KEY`). **Nunca subir `.env` a Git.**
3. Instalar dependencias e inicializar la base de datos:
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\pip.exe install -e ".[dev]"
   .\.venv\Scripts\python.exe -m app.db.init_cloud
   ```
4. Levantar Backend y Frontend en desarrollo:
   ```powershell
   # Terminal 1 (Backend :8000)
   cd backend
   .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000

   # Terminal 2 (Frontend :5173)
   cd frontend
   npm ci
   npm run dev -- --port 5173
   ```

### 3. Despliegue con Docker Compose (4 Contenedores) o en la Nube (Neon + Render)
- **Docker Compose oficial (`4` contenedores: `proxy` Caddy 2 TLS 1.3, `frontend`, `backend`, `db` `pgvector/pgvector:pg16`):**
  ```bash
  docker compose up --build -d
  ```
- **Despliegue en la Nube (`$0` — Neon PostgreSQL 16 + Render Web Service):**
  - **URL pública operativa (HTTPS):** `https://vetassist-6mrx.onrender.com`
  - Conectar el repositorio GitHub en Render mediante **Blueprint** (`render.yaml` + `Dockerfile.render`).
  - Definir `DATABASE_URL` (Neon PG16), `GEMINI_API_KEY`, `SEED_ADMIN_PASSWORD` y `SEED_DEMO_PASSWORD`.
  - Al iniciar, el contenedor ejecuta automáticamente `python -m app.db.init_cloud` (idempotente) y levanta `uvicorn` sirviendo `/api/v1/*` y el SPA React compilado bajo un único dominio HTTPS con `COOKIE_SECURE=true`.

### 4. Comandos de Operación, Recuperación y QA
- **Verificar salud y extensiones:** `GET /api/v1/health` (retorna estado BD, `pgvector`, `pgcrypto` y `tables: 18`).
- **Recuperar cuenta administrador sin SMTP:**
  ```powershell
  cd backend
  .\.venv\Scripts\python.exe -m app.db.cli_recover_admin --email admin@vetassist.cl
  ```
- **Ejecutar suite de QA completa:** `.\qa\run_qa_checks.ps1` (ejecuta `pytest --cov`, `ruff`, `mypy`, `bandit`, `pip-audit`, `vitest`, `eslint`, `vite build`, `npm audit`).

---

## Parte II — Manual de Usuario (`P01` a `P09`)

> **Aviso Clínico Permanente:** VetAssist es un prototipo académico de apoyo a la decisión clínica veterinaria felina. No sustituye el criterio del médico veterinario ni emite prescripciones autónomas.

### Flujo de Acceso (`P01`–`P02`)
- **`P01 · Inicio de Sesión`:** Ingresa correo institucional y contraseña (puedes mostrar/ocultar la clave con el ícono de ojo). Tras **5 intentos fallidos consecutivos**, la cuenta se bloquea automáticamente y se registra en auditoría.
- **`P02 · Cambio Obligatorio de Clave`:** Si el administrador te entregó una clave temporal (vigencia 24 h), el sistema exige cambiarla por una contraseña propia de al menos 12 caracteres (mayúscula, minúscula, número y símbolo) antes de operar.

### Flujo Clínico — Médico / Técnico Veterinario (`P03`–`P07`)
- **`P03 · Inicio clínico`:** Incluye el **Asistente inicial de triage felino** (4 preguntas paso a paso de consciencia, respiración, hemorragias/intoxicación y obstrucción urinaria, más relato/signos sutiles) que orienta automáticamente entre urgencia o consulta estable, junto a la lista de casos recientes y la bandeja de revisión clínica cruzada.
- **`P04 · Pacientes y tutores`:** Registra y edita gatos (nombre, sexo, esterilización) y datos del tutor con buscador en tiempo real (el contacto se cifra automáticamente con AES-256 en base de datos y nunca se envía a la IA).
- **`P05 · Nueva atención`:** Inicia con el triage guiado si no se ejecutó antes, permite agregar un paciente/tutor nuevo en línea (incluso en modo urgencia rápida), ingresar peso (`0.1–15.0 kg`) y anamnesis, solicitar sugerencias de signos desde el texto (`RF04`) y confirmar chips antes de pasar al diagnóstico diferencial.
- **`P06 · Diagnóstico diferencial`:** Muestra los signos confirmados del paciente y calcula diferenciales ordenados por puntaje sobre las **25 patologías felinas** del catálogo, con citas de *Muñoz Rascón et al. (2015)* y acceso directo a ver dosis de referencia.
- **`P07 · Dosificación y consulta bibliográfica`:**
  - *Calculadora:* elige entre **30 fármacos felinos** con posología verificada del manual e ingresa el peso (`0.1–15.0 kg`) para obtener el rango exacto en **`mg` y `mL`** (aritmética `Decimal`, sin IA) junto a su condición de venta SAG, además de un buscador en tiempo real sobre los **258 medicamentos felinos** totales (`228` importados del SAG + `30` posológicos).
  - *Consulta al manual clínico:* responde dudas clínicas citando página y ficha verificada, o informa falta de respaldo sin inventar contenido.

### Flujo Administrativo — Administrador (`P08`–`P09`)
*(Por privacidad Ley N° 21.719, el administrador no puede ver pacientes ni casos clínicos).*
- **`P08 · Gestión de Usuarios`:** Crea usuarios (genera clave temporal única visible una sola vez), habilita/deshabilita cuentas, desbloquea cuentas tras 5 fallos y restablece claves temporales.
- **`P09 · Catálogos SAG, Fichas y Bitácora`:** Sube archivos `.csv` o el Listado Excel `.xls` oficial del SAG (validados bajo `SEC-010`), redacta nuevos borradores de fichas clínicas para flujo `RF12`, publica fichas validadas por un revisor distinto (`revisor_id <> redactor_id`) indexándolas en `pgvector`, y consulta la bitácora inmutable de auditoría.
