---
title: Planificación Scrum (4 Sprints de 14 Días), Hitos INACAP, Dependencias y Responsables de VetAssist
version: 2.0
date_created: 2026-11-16
last_updated: 2026-11-21
owner: Equipo VetAssist (Sebastián Ortega Auriol, Francisco Cárcamo)
tags: [process, planning, scrum, jira, schedule, vetassist, sumativa-2]
---

# Introducción

Planificación oficial de **VetAssist** bajo metodología **Scrum adaptada a equipo de 2 integrantes** (con tablero visual Kanban WIP en Jira Cloud `inacapmail-vetassist.atlassian.net`, proyecto `SCRUM`), estructurada en **4 Sprints fijos (time-boxed) consecutivos de exactamente 2 semanas (14 días corridos)** a partir del `22-10-2026`, sin superposición ni mezcla de etapas: **Sprints 1 y 2 (`22-10` al `18-11-2026`) dedicados al 100 % a documentación, diseño y prototipado**, y **Sprints 3 y 4 (`19-11` al `16-12-2026`) dedicados al 100 % al desarrollo del MVP, pruebas QA formales y cierre técnico**. Las **4 fechas de entrega académica de TIHV43 Proyecto Integrado** (`05-11`, `26-11`, `15-12` y `17-12-2026`) se tratan exclusivamente como **hitos recordatorios externos** y no condicionan la duración ni el contenido de los Sprints. Los responsables y dependencias de las 19 tareas (`T01`–`T19`) están confirmados y sincronizados entre Sebastián Ortega Auriol (arquitectura, backend, BD, seguridad, QA y consolidación documental) y Francisco Cárcamo (UX/UI, prototipo, front-end, tablero Jira y manuales).

## 1. Purpose & Scope

Cubre los criterios de rúbrica `2.1.1.1` y `2.1.1.2` (5 puntos cada uno) y establece la separación estricta por etapas entre la **cadencia fija de Sprints de 14 días** y los **hitos recordatorios externos fijados por la asignatura**. Así, los **Sprints 1 y 2** cierran toda la documentación, diseño arquitectónico/BD/seguridad/QA, prototipo navegable e informe de la Unidad 2 al `18-11-2026` (quedando el `26-11-2026` únicamente como recordatorio externo de carga oficial en AAI), mientras que el **Sprint 3** arranca de lleno la construcción técnica del MVP desde el `19-11-2026`.

## 2. Definitions

| Término                   | Definición                                                                                                                                  |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| Sprint (14 días)          | Iteración fija (_time-boxed_) de 2 semanas exactas (`14 días corridos`), consecutiva y sin traslapes, con objetivo e incremento verificable |
| Hito Académico Externo    | Fecha oficial de evaluación fijada por INACAP (`05-11`, `26-11`, `15-12`, `17-12-2026`), independiente de la duración del Sprint            |
| Tablero Scrumban / Kanban | Flujo visual continuo en Jira (`Por hacer`, `En progreso`, `En revisión`, `Hecho`) con límites WIP dentro de cada Sprint de 14 días         |
| MoSCoW                    | Priorización: Must, Should, Could, Won't                                                                                                    |
| WIP                       | Trabajo en curso (_Work In Progress_): máximo `2` tareas simultáneas en progreso por integrante (`4` total) y `2` en revisión               |
| Code Freeze               | Congelamiento de código productivo en la Entrega de Software (`15-12-2026`) antes de la Defensa Final (`17-12-2026`)                        |

## 3. Requirements, Constraints & Guidelines

- **REQ-PLN-001:** cada tarea (`T01`–`T19`) posee fechas consistentes sin violar dependencias _Finish-to-Start_, responsable asignado, dependencia explícita y prioridad MoSCoW.
- **REQ-PLN-002:** tablero Jira con 4 columnas secuenciales: `Por hacer`, `En progreso` (límite WIP: máx. 2 por integrante / 4 total), `En revisión` (límite WIP: máx. 2 total) y `Hecho`.
- **REQ-PLN-003:** la cadencia del proyecto se compone estrictamente de **4 Sprints de 14 días exactos** sin sprints de duración irregular ni solapes de fechas.
- **REQ-PLN-004:** el alcance del MVP incluye el módulo de administración autogestionado para **2 cuentas precargadas (`seed`)**: `1 cuenta administrador` (`admin@vetassist.cl`) y `1 cuenta demo usuario_salud` (`terreno.demo@vetassist.cl`) en terreno (desbloqueo tras 5 intentos fallidos, restablecimiento de clave temporal en pantalla sin servidor SMTP, carga CSV del SAG según `SEC-010`, base de conocimiento _Muñoz Rascón et al. (2015)_ y auditoría).
- **CON-PLN-001:** equipo de 2 analistas programadores; plazo máximo improrrogable `17-12-2026`.
- **CON-PLN-002:** hitos recordatorios externos INACAP (sin alterar la planificación de los Sprints): `05-11-2026` (Eval. 1: `15 %`, Nota `6.6`), `26-11-2026` (Eval. 2: `20 %` — entrega en AAI del paquete documental ya cerrado en el Sprint 2), `15-12-2026` (Eval. 3: `30 %` — entrega de software MVP / _Code Freeze_) y `17-12-2026` (Eval. 4: `35 %` — Defensa Final posterior al cierre del Sprint 4).
- **CON-PLN-003:** la Sumativa 2 (`InformeVetAssist_Sumativa2.docx`, prototipo `/prototipo/index.html`, script `sql/schema_vetassist_pg16.sql` y paquete `Ortega-Carcamo-seccion-c1.zip`) queda **completada y revisada al cierre del Sprint 2 (`18-11-2026`, `SCRUM-30` / `T06`)**, utilizándose el `26-11-2026` (`< 23:00 h` en AAI) exclusivamente como fecha recordatoria de entrega oficial en plataforma, sin exponer código productivo ni mezclar redacción documental dentro del Sprint 3.
- **CON-PLN-004 (Descarte de fechas antiguas y separación por etapas):** las fechas tentativas del _Informe 1_ (`19-11`, `03-12`) y las iteraciones irregulares previas (incluyendo el antiguo `SCRUM Sprint 0`) están descartadas. Todo el proyecto opera con 4 Sprints fijos de 14 días (`Sprint 1: 22-10 al 04-11` [Doc. Parte 1], `Sprint 2: 05-11 al 18-11` [Doc. Parte 2 y Prototipo], `Sprint 3: 19-11 al 02-12` [Desarrollo MVP Fase 1], `Sprint 4: 03-12 al 16-12-2026` [Desarrollo MVP Fase 2 + Pruebas QA]) + 4 recordatorios externos INACAP.
- **GUD-PLN-001:** la priorización y seguimiento del tablero Jira es coordinada por Francisco Cárcamo junto con Sebastián Ortega.
- **GUD-PLN-002:** el stakeholder principal es el docente de la asignatura (Manuel Esteban Rojas Villarroel); los veterinarios y enfermeros en terreno son los usuarios directos; los tutores de mascotas son beneficiarios indirectos y titulares de su nombre y contacto mínimo almacenado cifrado en `pacientes` bajo la **Ley N° 19.628 y la Ley N° 21.719** (excluidos de toda llamada a IA según `RNF03`); y el **SAG** aporta el marco normativo oficial mediante carga manual CSV (`RF10`).

## 4. Interfaces & Data Contracts

### 4.1 Cronograma maestro, dependencias, prioridades y responsables (`T01`–`T19`)

Prioridad MoSCoW. Año `2026`. Todas las dependencias _Finish-to-Start_ respetan el orden cronológico exacto dentro de los 4 Sprints de 14 días:

| ID      | Actividad                                                                                                                                                                             | Sprint / Hito Externo      | Inicio     | Fin        | Responsable                               | Depende de         | Prioridad |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------- | ---------- | ---------- | ----------------------------------------- | ------------------ | --------- |
| **T01** | Diagnóstico, análisis normativo, encuesta ($n=11$) y backlog inicial (`SCRUM-1`..`5`, `18`, `19`)                                                                                     | Sprint 1 (Cerrado)         | 22-10-2026 | 04-11-2026 | Ambos (redacción: Sebastián)              | —                  | Must      |
| **T02** | Diseño detallado: Act. Formativas, Arquitectura 4+1, BD PG16, seguridad OWASP y QA (`SCRUM-20`..`24`)                                                                                 | Sprint 2 (Cerrado)         | 05-11-2026 | 15-11-2026 | Sebastián Ortega                          | T01                | Must      |
| **T03** | Perfiles UX/UI y prototipo interactivo de 9 pantallas en `/prototipo/index.html` (`SCRUM-27`, `SCRUM-28`)                                                                             | Sprint 2 (Cerrado)         | 06-11-2026 | 16-11-2026 | Francisco Cárcamo                         | T01                | Must      |
| **T04** | Planificación Jira (4 sprints), diagramas técnicos (`/diagrams/`) y 14 capturas del prototipo (`SCRUM-29`)                                                                            | Sprint 2 (Cerrado)         | 06-11-2026 | 17-11-2026 | Francisco Cárcamo                         | T01                | Must      |
| **T05** | Estructuración inicial de fichas felinas de _Muñoz Rascón et al. (2015)_ y armado del informe (`SCRUM-25`)                                                                            | Sprint 2 (Cerrado)         | 10-11-2026 | 17-11-2026 | Ambos (redacción: Sebastián)              | T01                | Must      |
| **T06** | **Cierre Documental Parte 2 (`SCRUM-30`, `SCRUM-26`):** revisión cruzada de `InformeVetAssist_Sumativa2.docx` y paquete `.zip` listo (hito recordatorio Eval. 2: `26-11` `< 23:00 h`) | Sprint 2 (Cerrado)         | 18-11-2026 | 18-11-2026 | Sebastián Ortega / Francisco Cárcamo      | T02, T03, T04, T05 | Must      |
| **T07** | Repo Git, Docker Compose (4 contenedores: `Caddy 2`, React, FastAPI, PG16 + `pgvector` + `pgcrypto`) y Alembic                                                                        | Sprint 3 (Activo)          | 19-11-2026 | 20-11-2026 | Sebastián Ortega                          | T02                | Must      |
| **T08** | Auth `argon2-cffi`/`PyJWT`, RBAC (`1 admin + 1 cuenta demo seed`) y bloqueo sin SMTP (`SCRUM-15`, `En progreso`)                                                                      | Sprint 3 (Activo)          | 21-11-2026 | 23-11-2026 | Sebastián Ortega                          | T07                | Must      |
| **T09** | Front-end React base: login, cambio de clave y Triage Emergencia/Consulta `P01`–`P04` (`SCRUM-10`, `En progreso`)                                                                     | Sprint 3 (Activo)          | 21-11-2026 | 25-11-2026 | Francisco Cárcamo                         | T03, T07           | Must      |
| **T10** | Anamnesis guiada `P04`/`P05`, cifrado `pgcrypto` Ley 21.719 y exclusión PII `RNF03` (`SCRUM-11`)                                                                                      | Sprint 3 (Activo)          | 26-11-2026 | 28-11-2026 | Francisco Cárcamo (apoyo: Sebastián)      | T08, T09           | Must      |
| **T11** | Carga/versionado de fichas _Muñoz Rascón et al. (2015)_ (`revisor != redactor`) e indexación `text-embedding-3-small` en `pgvector` (`SCRUM-16`)                                      | Sprint 3 (Activo)          | 24-11-2026 | 30-11-2026 | Sebastián Ortega                          | T05, T07           | Must      |
| **T13** | `MotorReglas` determinista en Python y pantalla React de diagnósticos diferenciales `P06` (`SCRUM-12`)                                                                                | Sprint 3 (Activo)          | 29-11-2026 | 02-12-2026 | Ambos (BE: Sebastián; FE: Francisco)      | T09, T10           | Must      |
| **T14** | Integración completa `ServicioRAG` (`Gemini 2.5 Flash`, filtro `RNF03`, umbral `0.75`) y vista `P07` (`SCRUM-13`)                                                                     | Sprint 4 (Futuro)          | 03-12-2026 | 05-12-2026 | Sebastián Ortega                          | T11, T13           | Should    |
| **T19** | Carga manual CSV del SAG (`SEC-010`), panel admin `P08`–`P09` y auditoría inmutable                                                                                                   | Sprint 4 (Futuro)          | 03-12-2026 | 06-12-2026 | Ambos (BE: Sebastián; UI: Francisco)      | T08, T11           | Must      |
| **T15** | `CalculadoraDosis` (`Decimal`, `0.1–15.0 kg`) y alerta de condición de venta SAG (`SCRUM-14`)                                                                                         | Sprint 4 (Futuro)          | 07-12-2026 | 09-12-2026 | Ambos (BE: Sebastián; UI: Francisco)      | T13, T19           | Should    |
| **T16** | Ejecución formal de suite QA (`pytest`, `vitest`, `k6`, `OWASP ZAP`, `PU-UX`, eval. RAG) (`SCRUM-17`)                                                                                 | Sprint 4 (Futuro)          | 10-12-2026 | 13-12-2026 | Ambos (QA auto: Sebastián; UX: Francisco) | T14, T15           | Must      |
| **T12** | **Hito Recordatorio Eval. 3 (30 %):** Entrega de software MVP funcional integrado (_Code Freeze_)                                                                                     | Recordatorio en Sprint 4   | 15-12-2026 | 15-12-2026 | Ambos                                     | T16                | Must      |
| **T17** | Manual Técnico/Usuario, verificación despliegue Docker sin código nuevo y ensayo de cierre (`SCRUM-31`, `SCRUM-32`)                                                                   | Sprint 4 (Futuro)          | 14-12-2026 | 16-12-2026 | Francisco Cárcamo / Sebastián Ortega      | T16                | Must      |
| **T18** | **Hito Recordatorio Eval. 4 (35 %):** Defensa Final presencial/comisión de cierre                                                                                                     | Recordatorio Post-Sprint 4 | 17-12-2026 | 17-12-2026 | Ambos                                     | T17                | Must      |

**Ruta crítica:** `T01 → T02 → T07 → T09 → T10 → T13 → T15 → T16 → T17 → T18` (10 tareas críticas de 19 totales, 50 días acumulados; empata en duración con la rama `... → T13 → T14 → T16`, pero `T14` posee 4 días de holgura antes de `T16`, mientras `T19 → T15` cierra el `09-12` sin holgura antes de `T16`).

### 4.2 Diagrama de dependencias (Ruta Crítica `T01`–`T19`)

```mermaid
flowchart LR
    T01["T01 Diagnóstico (22 oct - 04 nov)"] --> T02["T02 Diseño BD/Arq/QA"]
    T01 --> T03["T03 Prototipo 9 Pantallas"]
    T01 --> T04["T04 Jira y Diagramas"]
    T01 --> T05["T05 Fichas Muñoz Rascón et al."]
    T02 & T03 & T04 & T05 --> T06["T06 Cierre Doc Parte 2 (18 nov · Rec. Eval 2: 26 nov)"]
    T02 --> T07["T07 Repo, Docker 4 cont. y PG16"]
    T07 --> T08["T08 Auth RBAC (SCRUM-15)"]
    T03 & T07 --> T09["T09 React Triage P01-P04 (SCRUM-10)"]
    T08 & T09 --> T10["T10 Anamnesis + pgcrypto (SCRUM-11)"]
    T05 & T07 --> T11["T11 Fichas + pgvector (SCRUM-16)"]
    T09 & T10 --> T13["T13 MotorReglas + P06 (SCRUM-12)"]
    T11 & T13 --> T14["T14 ServicioRAG Gemini + RNF03 (SCRUM-13)"]
    T08 & T11 --> T19["T19 CSV SAG + Admin P08-P09"]
    T13 & T19 --> T15["T15 Calculadora Decimal + SAG (SCRUM-14)"]
    T14 & T15 --> T16["T16 Suite QA y PU-UX (SCRUM-17)"]
    T16 --> T12(["T12 Recordatorio Eval 3: 15 dic · Entrega MVP"])
    T16 --> T17["T17 Manuales y Cierre Sprint 4 (SCRUM-31/32)"]
    T17 --> T18(["T18 Recordatorio Eval 4: 17 dic · Defensa Final"])
```

### 4.3 Estructura de los 4 Sprints de 14 Días y Separación por Etapas (Corte 21-11-2026)

- **Sprint 1 (`22-10-2026` al `04-11-2026` — 14 días corridos · Estado: Cerrado · Etapa 1 Documentación):** Diagnóstico, marco normativo, encuesta ($n = 11$) e Informe 1 (`SCRUM-1` a `SCRUM-5`, `SCRUM-18`, `SCRUM-19`; `T01`, todas `Hecho`). El **05-11-2026** (hito recordatorio externo) se entregó la **Evaluación 1 (`15 %`)** obteniendo nota **`6.6`**.
- **Sprint 2 (`05-11-2026` al `18-11-2026` — 14 días corridos · Estado: Cerrado · Etapa 2 Documentación y Prototipo):** **100 % diseño técnico, prototipo e informe de la Unidad 2**: Arquitectura 4+1, modelo híbrido PostgreSQL 16 + `pgvector` + `pgcrypto` + `JSONB`, seguridad RBAC/OWASP, plan QA, prototipo interactivo de 9 pantallas en `/prototipo/index.html` y revisión cruzada completa del informe (`SCRUM-20` a `SCRUM-30`; `T02`–`T06`, todas `Hecho`). El **26-11-2026 (`< 23:00 h`)** opera únicamente como **recordatorio externo** de entrega en AAI (**Evaluación 2, `20 %`**) del paquete ya cerrado.
- **Sprint 3 (`19-11-2026` al `02-12-2026` — 14 días corridos · Estado: Activo al `21-11-2026` · Etapa 3 Desarrollo MVP Fase 1):** **100 % construcción técnica base del MVP** (`SCRUM-15, 10, 11, 16, 12`; `T07`–`T11, T13`, sin documentación de Sumativa 2): Docker Compose 4 contenedores + PG16/Alembic, Auth `argon2-cffi`/`PyJWT`, base React + Triage/Anamnesis con `pgcrypto`, carga/versionado de fichas _Muñoz Rascón et al. (2015)_ e indexación `pgvector`, y `MotorReglas` determinista en `P06`.
- **Sprint 4 (`03-12-2026` al `16-12-2026` — 14 días corridos · Estado: Futuro · Etapa 4 Desarrollo MVP Fase 2 + QA y Cierre):** Completa `ServicioRAG` (`Gemini 2.5 Flash`, `RNF03`), `CalculadoraDosis` (`Decimal`), carga manual CSV SAG (`SEC-010`) y panel admin (`SCRUM-13, 14`; `T14, T19, T15`), ejecuta la suite QA formal (`SCRUM-17`; `T16` del `10` al `13-12`), atiende el recordatorio externo **Evaluación 3 (`30 %` — Entrega de software MVP el `15-12-2026`, `T12`)** y concluye con manuales y preparación de defensa (`SCRUM-31, 32`; `T17`). Un día después se rinde el recordatorio **Evaluación 4 (`35 %` — Defensa Final el `17-12-2026`, `T18`)**.

### 4.4 Estimación de recursos

| Recurso             | Detalle                                                                                                                                                                                                                                             |
| ------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Personas            | 2 analistas programadores (Sebastián Ortega Auriol, Francisco Cárcamo)                                                                                                                                                                              |
| Dedicación estimada | ~10–12 h semanales por integrante durante los 4 sprints de 14 días (8 semanas totales: `22-10` al `16-12-2026`)                                                                                                                                     |
| Herramientas        | Jira Cloud (`SCRUM`), Git/GitHub, Docker Compose (`Caddy 2`, React, FastAPI, PostgreSQL 16 + `pgvector` + `pgcrypto`), prototipo web `/prototipo/index.html`, APIs OpenAI (`text-embedding-3-small`) y Google (`Gemini 2.5 Flash`), CSV oficial SAG |
| Costos              | Infraestructura local sin costo; consumo de APIs de IA mediante capas gratuitas / créditos académicos de prueba (uso acotado de 2 cuentas demo)                                                                                                     |

### 4.5 Tablero en Jira Cloud

Estados activos en `https://inacapmail-vetassist.atlassian.net/jira/software/projects/SCRUM/boards/1`: `Por hacer`, `En progreso` (`WIP máx. 2/persona`), `En revisión` (`WIP máx. 2 total`) y `Hecho`. Adicionalmente, las 4 entregas oficiales del docente (`05-11`, `26-11`, `15-12` y `17-12-2026`) figuran **fuera de los Sprints** como recordatorios externos marcados con `🟥` y bandera (`SCRUM-33` a `SCRUM-36`), de modo que son visibles en Calendario sin alterar ninguna iteración de 14 días. Las 3 capturas reales de Jira Cloud (`diagrams/jira-captura-tablero-sprint2.png`, `diagrams/jira-captura-backlog-4-sprints.png` y `diagrams/jira-captura-lista-cronograma.png`) se incorporan directamente en el informe Word.

## 5. Acceptance Criteria

- **AC-PLN-001:** Given el cronograma `T01`–`T19`, When se valida cada fila, Then respeta precedencias _Finish-to-Start_, responsable asignado, Sprint exacto de 14 días y prioridad MoSCoW.
- **AC-PLN-002:** Given la separación por etapas (Sprints 1–2 Documentación/Prototipo cerrados el `18-11-2026` y Sprints 3–4 Desarrollo/QA), When llega el recordatorio externo `26-11-2026`, Then `Ortega-Carcamo-seccion-c1.zip` se carga en AAI `< 23:00 h` sin interrumpir el desarrollo MVP del Sprint 3.
- **AC-PLN-003:** Given el término del desarrollo MVP el `15-12-2026` (hito recordatorio **Evaluación 3**), When cierra el **Sprint 4 (`16-12-2026`)**, Then la suite QA, manuales y ensayo quedan listos para la **Defensa Final (`17-12-2026`, Evaluación 4)**.

## 6. Test Automation Strategy

No aplica ejecución automatizada de software sobre la planificación; su cumplimiento se verifica al cierre de cada Sprint de 14 días, en cada corte evaluativo INACAP y mediante auditoría de consistencia contra `odd-alineacion-fechas-evaluaciones.md` y Jira Cloud.

## 7. Rationale & Context

Adoptar **4 Sprints fijos consecutivos de 14 días exactos** separados por etapas (**Sprints 1–2: Documentación, Diseño y Prototipo; Sprints 3–4: Desarrollo MVP y Pruebas QA**) y tratar las fechas académicas únicamente como **recordatorios externos** evita deformar iteraciones o mezclar entrega documental con desarrollo en el Sprint 3.

## 8. Dependencies & External Integrations

Tablero Jira Cloud `SCRUM` (`inacapmail-vetassist.atlassian.net`), calendario oficial de evaluaciones TIHV43 (`05-11`, `26-11`, `15-12`, `17-12-2026`), plataforma AAI INACAP y archivo CSV oficial del SAG (carga manual).

## 9. Examples & Edge Cases

- Retraso en el fichaje bibliográfico (`T10`): el esqueleto técnico del MVP (`T07`–`T09`) y el motor de reglas avanzan en paralelo con datos sintéticos etiquetados hasta completar las fichas de _Muñoz Rascón et al. (2015)_.
- Indisponibilidad temporal de un integrante: se respeta límite WIP y se priorizan estrictamente tareas `Must`.
- Variación de columnas en el CSV real del SAG: el validador `SEC-010` y mapeo de columnas en `T19` se ajustan al inicio del Sprint 4 antes de `T15`.

## 10. Validation Criteria

- Todas las tareas `Must` tienen responsable confirmado y dependencia válida cronológicamente.
- Los 4 Sprints suman exactamente 14 días cada uno (`22-10..04-11`, `05-11..18-11`, `19-11..02-12`, `03-12..16-12`) con `0` días sobrepuestos.
- Cero menciones a `SCRUM Sprint 0`, `15 días`, `21 días`, `19 días`, `2 días`, `06-11`, `27-11`, `passlib`, `python-jose` ni `Norsworthy`.

## 11. Related Specifications

- `odd-alineacion-fechas-evaluaciones.md`
- `spec-architecture-vetassist.md`
- `spec-process-vetassist-plan-pruebas.md`
- `spec-design-vetassist-ux.md`
