# Planilla de Requerimientos y Trazabilidad — VetAssist (EVA 3)

## 1. Requerimientos Funcionales (`RF01`–`RF12`)

| ID | Descripción del Requerimiento | Prioridad | Pantalla(s) | Endpoint(s) / Módulo Implementado | Prueba / Evidencia | Estado |
|---|---|---|---|---|---|---|
| **RF01** | Clasificar el caso clínico como **Emergencia** o **Consulta** al inicio | Must | `P05` | `POST /api/v1/casos` (`tipo: emergencia \| consulta`) | `PF-01`, `test_phase2` | Cumplido |
| **RF02** | Flujo abreviado de emergencia (`P05-A`) y registro de paciente felino con datos mínimos de tutor | Must | `P04`, `P05` | `/api/v1/pacientes`, `/api/v1/casos` | `PI-09`, `PF-01` | Cumplido |
| **RF03** | Registro guiado de signos clínicos en anamnesis (`P05-B`) | Must | `P05` | `GET /api/v1/signos`, `POST /api/v1/casos/{id}/signos` | `PF-02`, `test_phase2` | Cumplido |
| **RF04** | Extracción asistida de signos desde texto libre con **confirmación humana obligatoria** en chips | Must | `P05` | `POST /api/v1/casos/{id}/signos/extraer` + `POST /signos` (`ia_confirmado`) | `PI-09`, `PF-02` | Cumplido |
| **RF05** | Ranking diagnóstico diferencial **100 % determinista** (sin LLM) | Must | `P06` | `POST /api/v1/casos/{id}/sugerencias` (`app/domain/motor_reglas.py`) | `PU-01` (`95 %` cov) | Cumplido |
| **RF06** | Explicación del ranking con trazabilidad de signos coincidentes y alerta de emergencia | Must | `P06` | `motor_reglas.py` + `P06Asistencia.jsx` | `PF-01`, `test_phase3` | Cumplido |
| **RF07** | Mostrar cita bibliográfica exacta (*Muñoz Rascón et al., 2015, p. X*) y rótulo `"Sugerencia Clínica"` | Must | `P03`–`P07` | `ClinicalRibbon.jsx`, `SugerenciaResponse`, `servicio_rag.py` | `PF-01`, `PI-03` | Cumplido |
| **RF08** | Asistente conversacional **RAG** restringido a fichas `publicada` con umbral `>= 0.75` y negación controlada | Should | `P07` | `POST /api/v1/casos/{id}/chat` (`app/ai/servicio_rag.py`) | `PI-02`, `PI-03`, `eval_rag` (`19/20 = 95 %`) | Cumplido |
| **RF09** | Calculadora de dosis exacta por peso felino (`0.1–15.0 kg`) en `decimal.Decimal` (`mg` y `mL`, sin LLM) | Must | `P07` | `POST /api/v1/dosis/calcular` (`app/domain/calculadora_dosis.py`) — `30` fármacos felinos verificados del Cap. 28 | `PU-02`, `PF-03` (`94 %` cov, `30/30` OK) | Cumplido |
| **RF10** | Carga y actualización del catálogo real del **SAG** (`UPSERT` por `registro_sag`) con validación `SEC-010` y alerta de condición de venta | Must | `P07`, `P09` | `POST /api/v1/admin/cargas/sag-csv`, `GET /api/v1/medicamentos` (`228` fármacos reales SAG cargados) | `PU-03`, `PI-06`, `PF-03` (`87 %` cov) | Cumplido |
| **RF11** | Autenticación RBAC (`usuario_salud` / `administrador`), bloqueo 5x, clave temporal 24 h sin SMTP, paridad veterinario/técnico y anti-IDOR | Must | `P01`, `P02`, `P08` | `/api/v1/auth/*`, `/api/v1/admin/usuarios/*`, `cli_recover_admin.py` | `PI-04`, `PI-05`, `PI-07`, `PI-08` | Cumplido |
| **RF12** | Gestión y revisión clínica cruzada de fichas (`revisor_id <> redactor_id`), publicación única por enfermedad e indexación ACID en `pgvector` | Must | `P03`, `P09` | `/api/v1/fichas/{id}/validar`, `/api/v1/admin/fichas/{id}/publicar` | `PI-01`, `PI-02` | Cumplido |

---

## 2. Requerimientos No Funcionales (`RNF01`–`RNF08`)

| ID | Categoría | Meta Definida en EVA 2 | Resultado Real Verificado en EVA 3 | Estado |
|---|---|---|---|---|
| **RNF01** | Rendimiento | `PR-01` ranking `p95 < 3 s`; `PR-02` RAG `p95 < 10 s`; `0 %` HTTP 500 | `PR-01 p95 = 143.4 ms`; `PR-02 p95 = 3,534.9 ms`; `0` HTTP 500 ([http_latency_report.json](file:///c:/Users/sebas/Desktop/VetAssist/qa/evidencias/http_latency_report.json)) | Cumplido |
| **RNF02** | Seguridad OWASP | `Argon2id`, `PyJWT` `HttpOnly`+CSRF, sin `passlib`/`python-jose`/`eval`/`dangerouslySetInnerHTML`, SAST/SCA `0` críticos | `bandit` `0`, `ruff` `0`, `mypy` `0`, `pip-audit` `0`, `eslint` `0`, `npm audit --omit=dev` `0` High/Critical | Cumplido |
| **RNF03** | Privacidad (Leyes 19.628 y 21.719) | Cifrado AES-256 (`pgcrypto`) en `tutor_contacto_cifrado`; `0` PII hacia `ProveedorIA`; Admin sin acceso clínico (`403`) | Verificado en PostgreSQL 16 real (`BYTEA` cifrado + filtro regex `pii_filter.py` en `PI-09`) | Cumplido |
| **RNF04** | Integridad IA (Cero alucinación) | Umbral coseno `>= 0.75`, citas validadas desde BD y negación controlada bajo umbral | `19/20 (95.0 %)` y `5/5 (100 %)` negación controlada en [rag_eval_report.json](file:///c:/Users/sebas/Desktop/VetAssist/qa/evidencias/rag_eval_report.json) | Cumplido |
| **RNF05** | Usabilidad y Accesibilidad | Responsive escritorio + móvil (`<= 412 px`), WCAG 2.1 AA (`>= 44 px`), emergencia `< 2 min`, consulta `< 5 min` | Rediseño clínico sin jerga + menú hamburguesa móvil, tablas en tarjetas y inputs `16 px` validados; protocolo `PU-UX` en [protocolo_pu_ux.md](file:///c:/Users/sebas/Desktop/VetAssist/qa/protocolo_pu_ux.md) | Cumplido (MVP) |
| **RNF06** | Mantenibilidad y Cobertura | Cobertura `>= 80 %` en dominio Python; arquitectura desacoplada (`Adapter` `ProveedorIA`) | **92 %** cobertura real en `app/domain` + `app/core` (`12/12` `pytest` passed) | Cumplido |
| **RNF07** | Trazabilidad / Auditoría | Tabla `auditoria` inmutable (trigger + `REVOKE`) y `X-Request-ID` en cada petición | Trigger `trg_auditoria_inmutable` + `REVOKE` sobre `vetassist_app` verificados en vivo | Cumplido |
| **RNF08** | Portabilidad / Despliegue | Operable en entorno local, Docker Compose (4 contenedores) y nube HTTPS | Despliegue productivo verificado en `https://vetassist-6mrx.onrender.com` (Neon PG16 + Render Docker), `docker-compose.yml` (4 cont.) y PG16 local | Cumplido |
