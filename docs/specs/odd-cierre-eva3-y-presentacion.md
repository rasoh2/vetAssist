---
title: ODD — Cierre EVA 3, Presentación 15 Minutos y Defensa Final
version: 1.0
date_created: 2026-12-13
last_updated: 2026-12-13
owner: Equipo VetAssist (Sebastián Ortega Auriol, Francisco Cárcamo)
tags: [odd, eva-3, cierre, presentacion, defensa, jira, pu-ux, vetassist]
---

# ODD: Cierre EVA 3 (`15-12`), Presentación 15 min y Defensa Final (`17-12`)

Este documento define la lista operativa de cierre para terminar **VetAssist** sin contratiempos entre el **13 y el 17 de diciembre de 2026**, separando claramente **qué se puede avanzar de inmediato (trabajo autónomo)** y **qué depende de terceros o hitos de fecha**.

> **Regla de cierre:** Ir marcando cada ítem `[x]` uno por uno a medida que se verifique su criterio de término.

---

## 1. Mapa de Avance Inmediato vs. Dependencias Externas

| Grupo | Qué incluye | ¿Se puede avanzar hoy (`13-12`)? |
|---|---|---|
| **Bloque A — Autónomo** | Limpieza de cifras en Informe EVA 3, verificación de producción, creación de la presentación (15 min), guía de defensa oral EVA 3 y Plan B de demo | **Sí, 100 % hoy** |
| **Bloque B — Con pares / Empaquetado** | Prueba cronometrada `PU-UX` (2–3 participantes), volcado al informe, regeneración `.docx` + TOC Word, compresión `.rar` oficial | Parcial (requiere 2–3 compañeros para cronometrar) |
| **Bloque C — Hitos AAI, Jira y Defensa** | Subida a AAI (`< 23:00 h` del `15-12`), cierre `SCRUM-35`, cierre Sprint 4 (`16-12`), ensayo conjunto y Defensa (`17-12` + `SCRUM-36`) | Según fecha de hito |

---

## 2. Checklist Detallado por Outcome (Cerrar uno a uno)

### Bloque A — Lo que puedes avanzar AHORA MISMO

#### `ODD-CIERRE-01` · Coherencia numérica del Informe Final EVA 3
- **Por qué:** En `docs/entregables_eva3/generar_informe_eva3.py` y el `.docx` resultante coexisten cifras nuevas (**25 fichas** / **258 medicamentos**) con menciones heredadas (**5 fichas** / **230 medicamentos** en Secciones 5.4.2, 5.4.3 y 7.1).
- [x] **A1.1** Unificar las menciones heredadas en `docs/entregables_eva3/generar_informe_eva3.py` (`25 fichas clínicas` y `258 medicamentos en catálogo: 228 SAG + 30 posológicos`).
- [x] **A1.2** Revisar que `Tabla 4` (`RNF05`), `Tabla 7` (`PU-UX`) y `Tabla 9` (`T18`) queden listas para recibir los tiempos reales de `PU-UX` apenas se ejecute.
- **Criterio de término:** Script `generar_informe_eva3.py` actualizado sin contradicciones numéricas internas.

#### `ODD-CIERRE-02` · Verificación técnica de producción (`Render` + `Neon` + `Gemini`)
- [ ] **A2.1** Verificar `GET https://vetassist-6mrx.onrender.com/api/v1/health` (`status: ok`, `pgvector: true`, `pgcrypto: true`, `tables: 18`, `ai_provider_mode: gemini`).
- [ ] **A2.2** Recorrer en vivo el flujo completo de demo (`P01 → P05-A → P06 → P07 → P08 → P09`) en escritorio y móvil (`<= 412 px`) confirmando que no haya errores de consola ni respuestas 500.
- [ ] **A2.3** Verificar que las credenciales de prueba (`dra.sofia@vetassist.cl` y `admin@vetassist.cl`) y el texto clínico de demo funcionen a la primera.
- **Criterio de término:** Flujo de demo validado punta a punta sobre la URL productiva real.

#### `ODD-CIERRE-03` · Creación de la Presentación (10 min Slides + 5 min Demo en Vivo)
- [x] **A3.1** Definir el formato de apoyo visual (presentación HTML interactiva de 9 láminas en `3_entrega_eva3/presentacion_defensa_vetassist.html`, exportable a PDF con `Ctrl+P`) pensada para **10 minutos de exposición** seguidos de **5 minutos de demo en vivo al cierre**.
- [x] **A3.2** Incluir las láminas esenciales del guion (`0:00–10:00` slides | `10:00–15:00` demo en vivo):
  1. **Portada + Deslinde clínico** (`0:00–0:45`): VetAssist, equipo y alcance exclusivo felino (*prototipo académico CDSS*).
  2. **Problema, grupo objetivo y encuesta `n=11`** (`0:45–2:00`): urgencia `< 2 min`, consulta `< 5 min`, brecha en español y normativa SAG.
  3. **Objetivos y mapa de solución `P01`–`P09`** (`2:00–3:15`): flujo clínico (`P03`–`P07`) vs. gobierno (`P08`–`P09`), 25 patologías, 30 dosis, 228 SAG.
  4. **Arquitectura 4+1, despliegue `$0 CLP` y BD híbrida** (`3:15–4:45`): React 18 + FastAPI + PostgreSQL 16 único (`JSONB` + `pgvector` + `pgcrypto`) en Render + Neon.
  5. **Determinismo vs. IA aislada (`Adapter ProveedorIA`)** (`4:45–6:15`): `MotorReglas` y `CalculadoraDosis` en `Decimal` (0 alucinación) vs. Gemini RAG con umbral coseno `>= 0.75` y negación controlada.
  6. **Seguridad OWASP & Privacidad Ley 21.719** (`6:15–7:30`): `Argon2id`, `PyJWT HttpOnly`+CSRF, lockout 5x, RBAC `403`, filtro PII `RNF03`, `pgcrypto` AES-256 y bitácora inmutable.
  7. **Resultados QA (Esperado EVA 2 vs. Obtenido EVA 3)** (`7:30–8:45`): `pytest` 92 % cov, RAG 95 % (19/20 y 100 % negación), p95 `143.4 ms` / `3.5 s`, SAST/SCA 0 críticos y `PU-UX`.
  8. **Gestión Scrumban en Jira y Cierre** (`8:45–10:00`): 4 Sprints de 14 días, 36 incidencias, limitaciones declaradas y transición a **Demo en Vivo**.
  9. **Demo en Vivo al final (`10:00–15:00`, 5 min):** flujo rápido en producción (`P01 → P05-A → P06 → P07 → P08/P09`).
- [x] **A3.3** Asignar tiempos y quién habla en cada lámina (Sebastián vs. Francisco, sumando `<= 15:00 min`).
- **Criterio de término:** Archivo de presentación terminado y guion con tiempos asignados por expositor.

#### `ODD-CIERRE-04` · Guía de Defensa Oral Individual (EVA 3)
- [x] **A4.1** Crear `3_entrega_eva3/guia_defensa_oral_eva3.md` (equivalente actualizado de `2_entrega_eva2/guia_defensa_oral_eva2.md`, **excluido del `.rar`**), con respuestas precisas basadas en el código real:
  - Determinismo (`motor_reglas.py`, `calculadora_dosis.py` en `Decimal`) vs. LLM.
  - RAG anti-alucinación (`pgvector` HNSW, coseno `>= 0.75`, citas *Muñoz Rascón et al., 2015*, `MockProveedorIA`).
  - Seguridad (`Argon2id`, `HttpOnly`+`SameSite=Strict`+CSRF, lockout 5x, RBAC Admin `403`, `pgcrypto` AES-256, `pii_filter.py`, `trg_auditoria_inmutable`).
  - Gobernanza `RF12` (`revisor_id <> redactor_id`, publicación ACID) y carga SAG `SEC-010`.
  - Métricas QA reales y por qué `k6`/`ZAP` quedaron como scripts listos para entorno dedicado.
- **Criterio de término:** Guía de estudio revisada por ambos integrantes.

#### `ODD-CIERRE-05` · Plan B de Demo (Contingencia)
- [ ] **A5.1** Tener un set de capturas clave (o grabación corta de respaldo) por si falla Internet en sala o Gemini API presenta latencia/503 durante la defensa.
- [ ] **A5.2** Dejar una nota recordatoria para despertar `https://vetassist-6mrx.onrender.com` 30 minutos antes de la presentación (evitar *cold start* del plan gratuito de Render).
- **Criterio de término:** Respaldo offline probado y accesible en el notebook de exposición.

---

### Bloque B — Cierre de Pruebas `PU-UX` y Empaquetado Oficial (13 al 15 de diciembre)

#### `ODD-CIERRE-06` · Ejecución real de `PU-UX` y regeneración del Informe Final
- [x] **B6.1** Aplicar `qa/protocolo_pu_ux.md` en `https://vetassist-6mrx.onrender.com` en móvil (`M.O.`: `01:50` / `110 s` Escenario A, `03:00` / `180 s` Escenario B, sin ayuda, nota `5/5`).
- [x] **B6.2** Completar la tabla real en `qa/protocolo_pu_ux.md` y registrar las mejoras iteradas (`.btn-advance` en `P05`/`P06`, commit `f5e25cb`).
- [x] **B6.3** Volcar los resultados reales de `PU-UX` en `docs/entregables_eva3/generar_informe_eva3.py`, cambiar `RNF05` a `Cumplido` y `T18` a `Hecho`.
- [x] **B6.4** Regenerar `Informe_Final_EVA3_VetAssist_Grupo1_SeccionC1.docx` con TOC actualizado y copiarlo dentro de `3_entrega_eva3/Grupo Ortega-Cárcamo_Sección C1/`.
- **Criterio de término:** Informe `.docx` final sin ningún ítem `"En validación"` ni `"En curso"` en `T18`.

#### `ODD-CIERRE-07` · Empaquetado `.rar` y Entrega en AAI (`15-12-2026 < 23:00 h`)
- [ ] **B7.1** Verificar contenido limpio de `3_entrega_eva3/Grupo Ortega-Cárcamo_Sección C1/` (sin `.env`, sin `node_modules`, sin `.venv`, sin guías internas de defensa).
- [ ] **B7.2** Comprimir en formato **`.rar`** (según `TIHV43_GUÍA_ABPRO_U3.docx`) con nombre exacto **`Grupo Ortega-Cárcamo_Sección C1.rar`** y validar que descomprime sin errores.
- [ ] **B7.3** Subir **`Grupo Ortega-Cárcamo_Sección C1.rar`** a la plataforma AAI antes del límite (`15-12-2026 < 23:00 h`, idealmente antes de las `20:00 h`).
- [ ] **B7.4** Pasar **`SCRUM-35`** a `Hecho` en Jira Cloud.
- **Criterio de término:** Comprobante de entrega en AAI y `SCRUM-35` en `Hecho`.

---

### Bloque C — Cierre Jira, Ensayo y Defensa Final (16 y 17 de diciembre)

#### `ODD-CIERRE-08` · Cierre de Sprint 4 y Ensayo General (`16-12-2026`)
- [ ] **C8.1** Cerrar el **Sprint 4** en Jira Cloud (`16-12-2026`) y guardar captura del tablero completo por si se muestra en la defensa.
- [ ] **C8.2** Hacer 1 ensayo completo cronometrado de **15 minutos** entre Sebastián y Francisco (incluyendo la demo en vivo en `Render`).
- **Criterio de término:** Ensayo bajo `15:00 min` con transiciones fluidas entre ambos expositores.

#### `ODD-CIERRE-09` · Presentación y Defensa Oral (`17-12-2026`)
- [ ] **C9.1** Despertar la app en Render 30 min antes y abrir pestañas limpias (`P01`, Swagger/Health si aplica, presentación).
- [ ] **C9.2** Ejecutar la presentación de 15 min y responder preguntas individuales (Criterio IX).
- [ ] **C9.3** Pasar **`SCRUM-36`** a `Hecho` en Jira Cloud.
- **Criterio de término:** Defensa rendida y proyecto 100 % cerrado.
