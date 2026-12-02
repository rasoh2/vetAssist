---
title: ODD — Alineación de Cronograma, Documentación y Jira a 4 Sprints Scrum de 14 Días e Hitos INACAP
version: 3.0
date_created: 2026-11-17
last_updated: 2026-11-21
owner: Equipo VetAssist (Sebastián Ortega Auriol, Francisco Cárcamo)
tags: [odd, sdd, planning, jira, scrum, evaluaciones, vetassist]
---

# ODD: Alineación Integral de Sprints Scrum (14 Días) e Hitos INACAP (TIHV43)

Este documento define los **Outcomes (Resultados Esperados)**, contratos de fechas, tareas atómicas (`T01`–`T19`) y criterios de verificación para mantener sincronizados al **100 % al corte del 21-11-2026** toda la documentación (`spec/`, `diagrams/`, `prototipo/`, `InformeVetAssist_Sumativa2.docx`) y el tablero **Jira Cloud (`SCRUM`)**.

---

## 1. Fuente Única de Verdad: Cadencia Scrum (4 × 14 Días) vs. Hitos INACAP

> [!IMPORTANT] Separación Estricta de Etapas y Cajas Scrum (14 Días) vs. Recordatorios Externos:
> Las fechas tentativas del _Informe 1_ (`19-11`, `03-12`) y cualquier duración irregular anterior (sprints de 15, 21, 19 o 2 días, o `SCRUM Sprint 0`) **quedan completamente descartadas**. Siguiendo la disciplina Scrum pura, VetAssist ejecuta **4 Sprints fijos consecutivos (_time-boxed_) de exactamente 14 días corridos (2 semanas)** a partir del `22-10-2026`, sin superposición: **Sprints 1 y 2 (`22-10` al `18-11-2026`) = 100 % Documentación, Diseño y Prototipo**, y **Sprints 3 y 4 (`19-11` al `16-12-2026`) = 100 % Desarrollo del MVP, Pruebas QA y Cierre**. Las evaluaciones académicas de INACAP funcionan únicamente como **recordatorios externos en el calendario**.

### 1.1 Cadencia Scrum Oficial (4 Sprints Fijos de 14 Días Exactos)

| Sprint       | ID Jira   | Fechas Exactas               | Duración    | Estado al 21-11-2026                              | Etapa y Alcance Principal (`SCRUM-1`..`SCRUM-32` + Hitos `SCRUM-33`..`SCRUM-36`)                                                                                                                                                                                                                            |
| ------------ | --------- | ---------------------------- | ----------- | ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Sprint 1** | `id = 41` | `22-10-2026` al `04-11-2026` | **14 días** | **Completado (`100 % Hecho`, barra planificada)** | **Doc. Parte 1:** Diagnóstico, marco normativo, encuesta ($n = 11$) e Informe 1 (`SCRUM-1`..`5`, `18`, `19`; `T01`, `SCRUM-4` subtarea de `SCRUM-1`; todas `Hecho`, `duedate <= 2026-11-04`).                                                                                                                |
| **Sprint 2** | `id = 42` | `05-11-2026` al `18-11-2026` | **14 días** | **Completado (`100 % Hecho`, barra planificada)** | **Doc. Parte 2 y Prototipo:** Act. Formativas, Arquitectura 4+1, Modelo PG16 18 tablas, Seguridad RBAC/OWASP, Plan QA, Prototipo 9 pantallas e Informe Sumativa 2 revisado (`SCRUM-20`..`30`; `T02`–`T06`; todas `Hecho`, `duedate` entre `07-11` y `18-11-2026`).                                           |
| **Sprint 3** | `id = 37` | `19-11-2026` al `02-12-2026` | **14 días** | **Activo (`active`)**                             | **Desarrollo MVP Fase 1:** Docker Compose (4 cont.), PG16 + `pgvector` + `pgcrypto`, Auth `argon2-cffi`/`PyJWT`, Triage/Anamnesis P01–P05, carga de fichas _Muñoz Rascón et al. (2015)_ y `MotorReglas` determinista (`SCRUM-15, 10, 11, 16, 12`; `T07`–`T11, T13`; `duedate` entre `23-11` y `02-12-2026`). |
| **Sprint 4** | `id = 38` | `03-12-2026` al `16-12-2026` | **14 días** | **Futuro (`future`)**                             | **Desarrollo MVP Fase 2 + QA y Cierre:** `ServicioRAG`, `CalculadoraDosis` `Decimal` + CSV SAG (`SEC-010`) y React (`SCRUM-13, 14`), suite QA formal (`SCRUM-17`; `T16`) y Manuales/cierre técnico (`SCRUM-31, 32`; `T17`; `duedate` entre `05-12` y `16-12-2026`).                                          |

### 1.2 Recordatorios Externos de Evaluación INACAP (Fuera de Sprints: `SCRUM-33` a `SCRUM-36`)

| Hito / Clave Jira | Fecha Oficial                             | Ponderación | Alcance Académico (Fuera de las Cajas Scrum de 14 Días)                                                                                                                                                                                                |
| ----------------- | ----------------------------------------- | ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Evaluación 1 (`SCRUM-33`, `Hecho`)**  | **05 de noviembre de 2026**               | **15 %**    | Recordatorio externo marcado con `🟥` y bandera en Calendario: entrega Informe 1 (día posterior al cierre del **Sprint 1** el `04-11-2026`). **Nota obtenida: `6.6`.**                                                                               |
| **Evaluación 2 (`SCRUM-34`, `Por hacer`)** | **26 de noviembre de 2026 (`< 23:00 h`)** | **20 %**    | Recordatorio externo marcado con `🟥` y bandera en Calendario: carga en AAI de `InformeVetAssist_Sumativa2.docx`, diagramas y prototipo (`/prototipo/index.html`) — paquete **cerrado en Sprint 2 (`18-11-2026`)** fuera de Sprints 3–4.           |
| **Evaluación 3 (`SCRUM-35`, `Por hacer`)** | **15 de diciembre de 2026**               | **30 %**    | Recordatorio externo marcado con `🟥` y bandera en Calendario: entrega de software MVP funcional integrado (_Code Freeze_) durante la etapa final del **Sprint 4** (`T12`).                                                                            |
| **Evaluación 4 (`SCRUM-36`, `Por hacer`)** | **17 de diciembre de 2026**               | **35 %**    | Recordatorio externo marcado con `🟥` y bandera en Calendario: **Defensa Final** ante comisión (`T18`), realizada un día después del cierre formal del **Sprint 4** (`16-12-2026`).                                                                    |

---

## 2. Definición de Outcomes (Resultados Verificables)

### ODD-01: Especificaciones en `/spec/` Sincronizadas

- **Resultado esperado:** Los 7 archivos de `/spec/` reflejan sin contradicciones los **4 Sprints de 14 días** (`22-10..04-11`, `05-11..18-11`, `19-11..02-12`, `03-12..16-12`), los **4 Hitos externos INACAP** (`05-11`, `26-11`, `15-12`, `17-12`), **2 cuentas seed** sin SMTP (`terreno.demo@vetassist.cl` y `admin@vetassist.cl`), datos del tutor cifrados con `pgcrypto` AES-256 bajo Ley N° 21.719 y excluidos de IA (`RNF03`), libro único confirmado _Muñoz Rascón et al. (2015)_ (secciones/constantes felinas), `Caddy 2`, `OpenAI text-embedding-3-small` + `Google Gemini 2.5 Flash`, `argon2-cffi` + `PyJWT` y prototipo implementado en `/prototipo/index.html`.
- **Regla de verificación:** `0` ocurrencias de `Norsworthy`, `Feline Patient`, `Wiley-Blackwell`, `SCRUM Sprint 0`, `21 días`, `19 días`, `15 días`, `2 días`, `3 días`, `06-11`, `27-11`, `19-11-2026` (como hito Informe 1), `03-12` (como hito Informe 1), `SMTP`, `passlib` ni `python-jose`.

### ODD-02: Tablero Jira Cloud (`SCRUM`) y Capturas Sincronizados

- **Resultado esperado:**
  1. `Sprint 1` (`id = 41`): `22-10-2026` al `04-11-2026` (`14 días`), `SCRUM-1..5, 18, 19` en `Hecho` (`SCRUM-4` vinculada con `--parent SCRUM-1`; `duedate <= 2026-11-04`). Se mantiene sin transición `closed` retrospectiva hoy (`21-11`) porque Jira Cloud asigna `completeDate` al timestamp actual y estiraría la barra en Calendario hasta el `21-11`.
  2. `Sprint 2` (`id = 42`): `05-11-2026` al `18-11-2026` (`14 días`), las 11 tareas de Parte 2 (`SCRUM-20..30`, incluyendo revisión cruzada `SCRUM-30`) en `Hecho` (`duedate` entre `07-11` y `18-11-2026`), preservando su barra exacta `05–18 nov` sin traslapes en Calendario.
  3. `Sprint 3` (`id = 37`): `active` al `21-11-2026`, `19-11-2026` al `02-12-2026` (`14 días`), 5 tareas puras de desarrollo MVP (`SCRUM-15` y `SCRUM-10` en `En progreso`; `SCRUM-11`, `SCRUM-16` y `SCRUM-12` en `Por hacer`; `duedate` entre `23-11` y `02-12-2026`).
  4. `Sprint 4` (`id = 38`): `future`, `03-12-2026` al `16-12-2026` (`14 días`), `SCRUM-13, 14, 17, 31, 32` en `Por hacer` (`duedate` entre `05-12` y `16-12-2026`).
  5. **Recordatorios externos INACAP fuera de los Sprints (`SCRUM-33` a `SCRUM-36`):** creados sin asignación de sprint (`sprint = none`), con prioridad `Highest`, etiqueta `hito-inacap`, bandera (`Flagged = Impediment`) y prefijo `🟥` en fechas exactas (`05-11` en `Hecho`; `26-11`, `15-12` y `17-12-2026` en `Por hacer`).
  6. Las capturas reales de Jira Cloud (`diagrams/jira-captura-tablero-sprint2.png` [tablero activo Sprint 3], `diagrams/jira-captura-backlog-4-sprints.png` y `diagrams/jira-captura-lista-cronograma.png`) muestran la separación limpia de etapas, el estado real de las **36 incidencias** (`SCRUM-1..36`) y `0` traslapes de fechas en Calendario.

### ODD-03: Informe Word (`InformeVetAssist_Sumativa2.docx`), Diagramas y `.zip` Auditados

- **Resultado esperado:**
  1. Portada del Word con **Fecha de entrega: 26 de noviembre de 2026** e Índice (`TOC`) actualizado vía Word COM justo tras la portada.
  2. Los 6 diagramas técnicos (`diag-01`..`diag-06`) pasan `self_check.py = 0` y `verify_geometry.py = 0`, con **18 tablas exactas** en `diag-05`.
  3. Prototipo `/prototipo/index.html` + 14 capturas PNG consistentes en `prototipo/capturas/`.
  4. Paquete final `Ortega-Carcamo-seccion-c1.zip` con exactamente **38 entradas** (`1` `.docx` + `21` `diagrams/` + `15` `prototipo/` + `1` `sql/schema_vetassist_pg16.sql`), excluyendo `/spec/`, `Manual_clinico_del_perro_y_el_gato.pdf`, `guia_defensa_oral_eva2.md`, `/backup_docs/` y `~$*`.

---

## 3. Cronograma Maestro Verificado (`T01` a `T19` — Sin Solapes FS)

| ID  | Actividad                                                                                                                                                                          | Sprint / Hito Externo      | Inicio     | Fin        | Responsable                               | Depende de         | Prioridad |
| --- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------- | ---------- | ---------- | ----------------------------------------- | ------------------ | --------- |
| T01 | Diagnóstico, marco normativo, encuesta ($n=11$) y Backlog inicial (`SCRUM-1..5, 18, 19`)                                                                                           | Sprint 1 (Cerrado)         | 22-10-2026 | 04-11-2026 | Ambos (redacción: Sebastián)              | —                  | Must      |
| T02 | Diseño detallado: Act. Formativas, Arquitectura 4+1, BD PG16, Seguridad RBAC/OWASP y Plan QA (`SCRUM-20..24`)                                                                      | Sprint 2 (Cerrado)         | 05-11-2026 | 15-11-2026 | Sebastián Ortega                          | T01                | Must      |
| T03 | Perfiles UX/UI y Prototipo interactivo de 9 pantallas en `/prototipo/index.html` (`SCRUM-27`, `SCRUM-28`)                                                                          | Sprint 2 (Cerrado)         | 06-11-2026 | 16-11-2026 | Francisco Cárcamo                         | T01                | Must      |
| T04 | Planificación Jira (4 sprints), diagramas técnicos (`/diagrams/`) y 14 capturas del prototipo (`SCRUM-29`)                                                                         | Sprint 2 (Cerrado)         | 06-11-2026 | 17-11-2026 | Francisco Cárcamo                         | T01                | Must      |
| T05 | Estructuración inicial de fichas felinas de _Muñoz Rascón et al. (2015)_ y armado del informe (`SCRUM-25`)                                                                         | Sprint 2 (Cerrado)         | 10-11-2026 | 17-11-2026 | Ambos (redacción: Sebastián)              | T01                | Must      |
| T06 | **Cierre Documental Parte 2 (`SCRUM-30`, `SCRUM-26`):** revisión cruzada `InformeVetAssist_Sumativa2.docx` y paquete `.zip` listo (hito recordatorio Eval. 2: `26-11` `< 23:00 h`) | Sprint 2 (Cerrado)         | 18-11-2026 | 18-11-2026 | Ambos                                     | T02, T03, T04, T05 | Must      |
| T07 | Repo Git, Docker Compose (4 cont.: `Caddy 2`, React, FastAPI, PG16 + `pgvector` + `pgcrypto`) y Alembic                                                                            | Sprint 3 (Activo)          | 19-11-2026 | 20-11-2026 | Sebastián Ortega                          | T02                | Must      |
| T08 | Auth `argon2-cffi`/`PyJWT`, RBAC (`1 admin + 1 demo seed`) y bloqueo sin SMTP (`SCRUM-15`, `En progreso`)                                                                          | Sprint 3 (Activo)          | 21-11-2026 | 23-11-2026 | Sebastián Ortega                          | T07                | Must      |
| T09 | Front-end React base: login, cambio clave y clasificación Emergencia/Consulta `P01`–`P04` (`SCRUM-10`, `En progreso`)                                                              | Sprint 3 (Activo)          | 21-11-2026 | 25-11-2026 | Francisco Cárcamo                         | T03, T07           | Must      |
| T10 | Anamnesis guiada `P04`/`P05`, cifrado `pgcrypto` Ley 21.719 y filtro `RNF03` (`SCRUM-11`)                                                                                          | Sprint 3 (Activo)          | 26-11-2026 | 28-11-2026 | Francisco Cárcamo (apoyo: Sebastián)      | T08, T09           | Must      |
| T11 | Carga/versionado de fichas _Muñoz Rascón et al. (2015)_ (`revisor != redactor`) e indexación `pgvector` (`SCRUM-16`)                                                               | Sprint 3 (Activo)          | 24-11-2026 | 30-11-2026 | Sebastián Ortega                          | T05, T07           | Must      |
| T13 | `MotorReglas` determinista en Python y UI de ranking diagnóstico `P06` con citas (`SCRUM-12`)                                                                                      | Sprint 3 (Activo)          | 29-11-2026 | 02-12-2026 | Ambos (BE: Sebastián; FE: Francisco)      | T09, T10           | Must      |
| T14 | `ServicioRAG` completo (`text-embedding-3-small` + `Gemini 2.5 Flash`, filtro `RNF03`, umbral `>= 0.75`) (`SCRUM-13`)                                                              | Sprint 4 (Futuro)          | 03-12-2026 | 05-12-2026 | Sebastián Ortega                          | T11, T13           | Should    |
| T19 | Carga manual CSV SAG (`SEC-010`), panel de administración `P08`–`P09` y auditoría inmutable                                                                                        | Sprint 4 (Futuro)          | 03-12-2026 | 06-12-2026 | Ambos (BE: Sebastián; UI: Francisco)      | T08, T11           | Must      |
| T15 | `CalculadoraDosis` (`Decimal`, `0.1–15.0 kg`) y alerta condición de venta SAG en UI (`SCRUM-14`)                                                                                   | Sprint 4 (Futuro)          | 07-12-2026 | 09-12-2026 | Ambos (BE: Sebastián; UI: Francisco)      | T13, T19           | Should    |
| T16 | Ejecución formal de suite QA sobre MVP congelado (`pytest`, `vitest`, `k6`, `OWASP ZAP`, `PU-UX`, ~20 preguntas RAG) (`SCRUM-17`)                                                  | Sprint 4 (Futuro)          | 10-12-2026 | 13-12-2026 | Ambos (QA auto: Sebastián; UX: Francisco) | T14, T15           | Must      |
| T12 | **Hito Recordatorio Eval. 3 (30 %):** Cierre técnico de software y entrega de MVP funcional integrado (_Code Freeze_)                                                              | Recordatorio en Sprint 4   | 15-12-2026 | 15-12-2026 | Ambos                                     | T16                | Must      |
| T17 | Manual Técnico/Usuario, verificación despliegue Docker sin código nuevo y empaquetado final (`SCRUM-31`, `SCRUM-32`)                                                               | Sprint 4 (Futuro)          | 14-12-2026 | 16-12-2026 | Francisco Cárcamo / Sebastián Ortega      | T16                | Must      |
| T18 | **Hito Recordatorio Eval. 4 (35 %):** Defensa Final ante comisión (un día post-cierre del Sprint 4)                                                                                | Recordatorio Post-Sprint 4 | 17-12-2026 | 17-12-2026 | Ambos                                     | T17                | Must      |
