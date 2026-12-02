---
title: ADR — Registro de Ajustes Técnicos de Implementación (EVA 2 → EVA 3)
version: 1.0
date_created: 2026-11-25
last_updated: 2026-11-25
owner: Equipo VetAssist (Sebastián Ortega Auriol, Francisco Cárcamo)
tags: [adr, arquitectura, eva-3, trazabilidad, vetassist]
---

# Memorándum / Registro de Decisiones Arquitectónicas (EVA 2 → EVA 3)

Este registro documenta de forma transparente los ajustes operativos acordados por el equipo al pasar del diseño (EVA 2) a la implementación del software MVP (EVA 3). **El stack central del Informe 2 se conserva íntegramente** (`React`, `Python 3.12 + FastAPI`, `PostgreSQL 16 + JSONB + pgvector 1536d + pgcrypto`, `Argon2id`, `PyJWT`, `Caddy 2` y `Docker Compose`).

---

## ADR-001: Unificación de Embeddings y Generación en Google Gemini API (vía `ProveedorIA`)

- **Estado:** Aprobado por el equipo (`25-11-2026`).
- **Contexto:** En el Informe 2 se especificó `OpenAI text-embedding-3-small` (`1536` dims) para embeddings y `Google Gemini 2.5 Flash` para redacción RAG, ambos encapsulados detrás de la interfaz `ProveedorIA` (patrón *Adapter*, Vista Lógica `Figura 4`). Al iniciar el desarrollo, OpenAI exige prepago con tarjeta, mientras que Google AI Studio ofrece capa gratuita para fines académicos sin costo adicional (`$0 CLP`).
- **Decisión:** Implementar el adaptador principal de `ProveedorIA` unificado sobre **Google Gemini API** (`gemini-embedding-001` con `output_dimensionality=1536` + `Gemini 2.5 Flash`, temperatura `<= 0.2`), manteniendo `MockProveedorIA` determinista para desarrollo y pruebas automatizadas (`pytest`), y dejando abierta la interfaz `ProveedorIA` para enchufar OpenAI si se configura `OPENAI_API_KEY`.
- **Impacto y trazabilidad:**
  - **Cero cambios en el modelo de datos:** `ficha_fragmentos.embedding` conserva exactamente `vector(1536)`, índice `HNSW` (`vector_cosine_ops`) y trazabilidad de `embedding_modelo`.
  - **Cero cambios en dominio clínico:** `MotorReglas` y `CalculadoraDosis` (`Decimal`) siguen siendo 100 % deterministas en Python sin LLM.
  - **Validación arquitectónica:** demuestra en la práctica el valor del patrón *Adapter* diseñado en EVA 2.

---

## ADR-002: Entorno Local Nativo Liviano para Desarrollo Diario (8 GB RAM) + `docker-compose.yml` Oficial para Entrega

- **Estado:** Aprobado por el equipo (`25-11-2026`).
- **Contexto:** El equipo de desarrollo principal cuenta con Windows 11 Home y `8 GB` de RAM total (`~2 GB` libres en uso normal), donde ejecutar Docker Desktop + WSL2 de forma continua degrada severamente la velocidad de desarrollo.
- **Decisión:**
  1. Para desarrollo diario 100 % local (sin nube ni dependencia de internet para la base de datos), ejecutar **PostgreSQL 16 + `pgvector` + `pgcrypto`** nativo en Windows (`~60 MB` RAM), junto a **FastAPI (`uvicorn`)** en Python 3.12 y **React (`vite`)** en Node 24.
  2. Mantener en el repositorio el **`docker-compose.yml` completo de 4 contenedores** (`proxy: Caddy 2`, `frontend`, `backend`, `db: pgvector/pgvector:pg16`), compartiendo el 100 % del código y variando únicamente `DATABASE_URL` en `.env`, para despliegue y verificación oficial de EVA 3.
- **Impacto:** Cero cambios en código fuente ni en el esquema de 18 tablas; máxima velocidad de desarrollo y pruebas reales sobre PostgreSQL 16 local desde la Fase 0.
