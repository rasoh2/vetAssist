# Acta de Proyecto — VetAssist

| Campo | Detalle |
|---|---|
| **Nombre del Proyecto** | **VetAssist** — Plataforma Web de Apoyo a la Decisión Clínica Veterinaria (CDSS Felino) |
| **Asignatura / Código** | Proyecto Integrado (`TIHV43`) — INACAP |
| **Sección / Grupo** | Sección C1 — Grupo 1 |
| **Equipo Líder** | Sebastián Ortega Auriol (Arquitectura, Backend, BD, Seguridad, QA) · Francisco Cárcamo (UX/UI, Prototipo, Frontend, Tablero Jira, Manuales) |
| **Período de Ejecución** | 22 de octubre de 2026 al 17 de diciembre de 2026 (`4` Sprints de 14 días bajo Scrumban) |
| **Repositorio Oficial** | `https://github.com/rasoh2/vetAssist` |
| **Estado del Software** | Prototipo académico funcional (MVP integrado, no apto para decisiones sobre pacientes reales) |

---

## 1. Propósito y Alcance del Proyecto
Construir una aplicación web responsive (escritorio y móvil en terreno/clínica) de **apoyo a la decisión clínica veterinaria en especie felina**, que ayude a médicos y técnicos veterinarios a estructurar triage y anamnesis, obtener sugerencias diagnósticas diferenciales deterministas con citas verificables (*Muñoz Rascón et al., 2015*), calcular rangos de dosificación exactos (`decimal.Decimal`) con verificación de condición de venta SAG, y consultar un asistente RAG con control estricto anti-alucinación (`similitud >= 0.75`).

### Límites y Exclusiones Explícitas
- **Alcance de especie:** exclusivamente **felinos** (peso `0.1–15.0 kg`) para acotar riesgo toxicológico interespecie.
- **Deslinde clínico:** VetAssist **no sustituye el juicio del médico veterinario**, no prescribe de forma autónoma ni emite diagnósticos definitivos; toda salida muestra el rótulo permanente `"Sugerencia Clínica"`.
- **Fuera de alcance MVP:** agenda comercial, facturación, envío de correos SMTP, portal de tutores y atención de pacientes reales sin validación veterinaria colegiada.

---

## 2. Objetivos Aprobados
- **Objetivo General:** Implementar un software web seguro, auditable y operable en escritorio y móvil que respalde la toma de decisiones clínicas felinas mediante reglas deterministas, cálculo posológico exacto y recuperación documental citada.
- **Objetivos Específicos:**
  1. Construir las 9 interfaces responsive (`P01`–`P09`) bajo accesibilidad WCAG 2.1 AA con lenguaje clínico libre de jerga técnica, menú móvil colapsable y segregación por rol (`usuario_salud` / `administrador`).
  2. Implementar un modelo de datos híbrido en PostgreSQL 16 (`18` tablas relacionales, `JSONB` GIN, `pgvector` HNSW `1536d`, `pgcrypto` AES-256), poblarlo con `25` fichas clínicas felinas reales (`33` signos) e integrar el catálogo real del SAG (`228` medicamentos felinos + `30` referencias posológicas verificadas).
  3. Desarrollar el backend FastAPI aplicando desarrollo seguro (`Argon2id`, `PyJWT` `HttpOnly` + CSRF, bloqueo 5x, filtro PII `RNF03`, regla `SEC-010`, auditoría inmutable).
  4. Desplegar el entorno operacional (local/Docker + nube `Neon` + `Render`) y ejecutar el plan de pruebas QA comparando resultados esperados vs. obtenidos.

---

## 3. Hitos y Entregables Principales

| Hito | Fecha | Entregable | Estado |
|---|---|---|---|
| **Sprint 1 (`22 oct – 04 nov`)** | `05-11-2026` | Diagnóstico, encuesta (`n=11`), Backlog e Informe EVA 1 (`10 %`) | Completado |
| **Sprint 2 (`05 nov – 18 nov`)** | `26-11-2026` | Arquitectura 4+1, DDL PG16, Seguridad, Plan QA, Prototipo `P01`–`P09` e Informe EVA 2 (`20 %`) | Completado |
| **Sprint 3 (`19 nov – 02 dic`)** | `02-12-2026` | Backend FastAPI, PostgreSQL 16 real, Auth/RBAC, Pacientes `pgcrypto`, Fichas reales y `MotorReglas` | Completado |
| **Sprint 4 (`03 dic – 16 dic`)** | `15-12-2026` | `25` fichas felinas (`33` signos), `30` fármacos posológicos + `228` SAG, RAG Gemini (`95 %`), rediseño clínico/móvil, despliegue nube, QA formal, Informe EVA 3 y `Grupo 1_Sección C1.rar` (`30 %`) | Completado / En cierre |
| **Defensa Final** | `17-12-2026` | Presentación y defensa individual del proyecto (`35 %`) | Pendiente |

---

## 4. Decisiones Arquitectónicas Registradas (ADRs)
- **`ADR-001`:** Unificación del adaptador `ProveedorIA` en **Google Gemini API** (`gemini-embedding-001` a `1536` dims + `gemini-flash-lite-latest` con fallback automático) para capa gratuita `$0`, manteniendo `MockProveedorIA` para pruebas offline.
- **`ADR-002`:** Estrategia dual de infraestructura: desarrollo diario local nativo (PostgreSQL 16 + `pgvector` en `~60 MB` RAM), `docker-compose.yml` oficial de 4 contenedores para entorno Docker, y despliegue gratuito en nube (**Neon PG16 + Render HTTPS**) para demostración y pruebas móviles `PU-UX`.
