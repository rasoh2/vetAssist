---
title: Diseño UX/UI de VetAssist (lineamientos, navegación y prototipo de 9 pantallas)
version: 1.1
date_created: 2026-11-16
last_updated: 2026-11-21
owner: Equipo VetAssist (Sebastián Ortega Auriol, Francisco Cárcamo)
tags: [design, ux, ui, navigation, prototype, wcag, vetassist, sumativa-2]
---

# Introducción

Lineamientos de experiencia e interfaz de VetAssist para atención felina **en terreno/campo**, derivados de la encuesta del informe 1 ($n = 11$). Los veterinarios y enfermeros en terreno son los **usuarios directos** del sistema; el stakeholder principal es el docente de la asignatura; los tutores de mascotas no son usuarios de la app, pero son beneficiarios indirectos y titulares de sus datos de contacto mínimos (`tutor_nombre` y `tutor_contacto_cifrado` almacenados en `pacientes` bajo la Ley N° 19.628 y la Ley N° 21.719, invisibles al administrador y excluidos de toda llamada a la API externa de IA según `RNF03`). El **prototipo interactivo de alta fidelidad de las 9 pantallas (`P01` a `P09`) ya está implementado** en `/prototipo/index.html` desde el Sprint 2 con conmutador entre vista escritorio (`1220 px`) y móvil en terreno (`412 px`), quedando la prueba cronometrada formal con 3 usuarios externos (`PU-UX`) planificada para el **Sprint 4 (`03–16 dic`)**.

## 1. Purpose & Scope

Cubre los criterios de rúbrica `2.1.3.5`, `2.1.3.6` y `2.1.3.7` (5 puntos cada uno) y el apartado completo UX/UI del informe Sumativa 2, limitando la interfaz a 9 pantallas esenciales con separación estricta entre el flujo clínico y el panel de administración.

## 2. Definitions

| Término | Definición |
|---|---|
| Proto-persona | Perfil arquetípico basado en el levantamiento del sondeo ($n = 11$) y contexto de terreno |
| Prototipo interactivo | Maqueta navegable de alta fidelidad (`/prototipo/index.html`) con las 9 pantallas (`P01`–`P09`), flujo clicable y modos escritorio/móvil |
| WCAG 2.1 AA | Pautas de accesibilidad web exigiendo contraste $\ge 4{,}5{:}1$ en texto normal y objetivos táctiles $\ge 44 \times 44\text{ px}$ |

## 3. Requirements, Constraints & Guidelines

- **REQ-UX-001:** interfaz en español, limpia, operable en computador (`1220 px`) y celular en terreno (`412 px`, `RNF05`; encuesta: computador 9, celular 8, tablet 4).
- **REQ-UX-002:** el flujo abreviado de emergencia (`P04` → `P05-A` → `P06`) se completa en `< 2 minutos`; la anamnesis completa (`P05-B`), en `< 5 minutos`.
- **REQ-UX-003:** toda sugerencia en `P06` y respuesta RAG en `P07` exhibe el rótulo visible `"Sugerencia — decisión del médico veterinario"` y cita editorial exacta (*Muñoz Rascón et al., 2015, 2.ª ed., p. X*).
- **REQ-UX-004:** consistencia visual garantizada mediante tokens unificados: paleta Teal clínico `#0F766E` / `#0D9488`, Navy `#0B192C`, Rose emergencia `#E11D48`, Amber advertencia `#B45309`, Emerald `#047857`, fondo `#F1F5F9` / `#FFFFFF`, tipografías `Plus Jakarta Sans` + `JetBrains Mono`, grilla base de `8 px`, padding `20 px` y radios `8 / 12 / 16 px`.
- **REQ-UX-005:** diseño responsive con puntos de quiebre: Móvil (`< 768 px`, captura en `412 px` con barra inferior táctil operable $\ge 44\text{ px}$), Tablet (`768–1024 px`) y Escritorio (`> 1024 px`, captura en `1220 px` con sidebar izquierdo de `240 px`).
- **REQ-UX-006:** el prototipo permite navegar de punta a punta por rol: flujo clínico (`P01` → `[P02]` → `P03` → `P04` → `P05` → `P06` → `P07`) y flujo administrativo (`P01` → `[P02]` → `P08` ↔ `P09`).
- **REQ-UX-007:** la app es autogestionada en `P08`–`P09` para la cuenta única de administrador (`seed`): desbloqueo tras 5 intentos fallidos, restablecimiento de clave temporal desplegada una sola vez en pantalla (sin servidor SMTP ni alta masiva en el MVP), carga manual de CSV del SAG (`SEC-010`), gestión/revisión de fichas bibliográficas y auditoría, sin acceso a casos clínicos (`HTTP 403/404`).
- **REQ-UX-008:** el login (`P01`) muestra un mensaje genérico ante credenciales inválidas y el aviso `"Cuenta bloqueada: contacte al administrador"` al 5.° fallo; la cuenta única de administrador dispone de liberación automática a los 15 minutos y comando CLI en Docker (sin recuperación por correo SMTP en el MVP).
- **REQ-UX-009:** veterinario y enfermero visualizan exactamente las mismas pantallas (`P03`–`P07`) y funciones clínicas.
- **CON-UX-001:** los datos personales del tutor en `P04` se limitan estrictamente a nombre (`tutor_nombre`) y teléfono de contacto (`tutor_contacto_cifrado`, cifrado AES-256 con `pgcrypto`) rotulados con aviso visible de cumplimiento **Ley N° 21.719**, invisibles al administrador y excluidos de toda invocación a la API de IA (`RNF03`, `badge RNF03` en `P05`).
- **CON-UX-002:** se mantienen exactamente 9 pantallas esenciales sin módulos comerciales ajenos al acto clínico (sin agenda ni facturación).
- **GUD-UX-001:** evitar sobrecarga visual y terminología de infraestructura en botones clínicos; máximo 3 bloques de información por pantalla.
- **GUD-UX-002:** cumplimiento de accesibilidad **WCAG 2.1 AA**: relación de contraste $\ge 4{,}5{:}1$ en todo texto normal/etiqueta/botón, asociación explícita `<label for>` ↔ `<input id>`, controles interactivos navegables por teclado con `:focus-visible`, landmarks semánticos (`<main>`, `<nav>`, `<h1>`) e iconos complementarios al color en alertas.

## 4. Interfaces & Data Contracts

### 4.1 Proto-personas (basadas en el sondeo $n = 11$ y escenario en terreno)

| Persona | Perfil y Contexto en Terreno | Necesidad Principal | Fuente del Dato |
|---|---|---|---|
| **Dra. Camila Rojas** — Veterinaria recién egresada | 1 año de experiencia; atiende emergencias y domicilios felinos **en terreno/campo** sin colegas cercanos desde su celular y portátil | Anamnesis rápida, alertas de constantes vitales y ranking diferencial con cita editorial | Encuesta ($n=11$) e Informe 1 (usuario objetivo) |
| **Matías Vera** — Enfermero veterinario en terreno | Asiste procedimientos domiciliarios y rurales en terreno con permisos operativos idénticos al médico veterinario | Registro guiado en menos de 2 minutos, chips claros de confirmación y dosis exactas | Definición de paridad funcional del proyecto (`RF11`) |
| **Sebastián Ortega** — Administrador único (MVP) | Opera la plataforma desde el panel web (`P08`–`P09`) sin acceder jamás a casos clínicos ni datos de tutores (`403/404`) | Desbloquear/restablecer la cuenta clínica demo sin SMTP, cargar CSV del SAG y auditar | Requisito de plataforma autogestionada (`RF10–RF12`) |

### 4.2 Funcionalidades clave priorizadas (sincronizadas con Actividades Formativas U2)

| Prioridad | Funcionalidad | Evidencia / Origen |
|---|---|---|
| 1 | Triage emergencia/consulta (`HU01`, `P04`) con resguardo Ley N° 21.719 | `4,3/5` en sondeo (`I1: 25/25`) |
| 2 | Ranking determinista de diferenciales con fuente citada (*Muñoz Rascón et al., 2015*) (`HU03`, `P06`) | `4,3/5` y citas `4,5/5` (`I1/I2: 25/25`) |
| 3 | Anamnesis guiada y extracción clínica confirmada con anonimización RNF03 (`HU02`, `P05`) | `4,2/5` en sondeo (`I2: 25/25`) |
| 4 | Asistente RAG restringido a fichas publicadas (`HU04`, `P07`) | `Should` / anti-alucinación (`I3: 24/25`) |
| 5 | Calculadora de dosis (`Decimal`) y condición de venta SAG (`HU05`, `P07`) | `3,8/5` y `3,1/5` (`I6: 24/25`, `I5: 22/25`) |
| 6 | Panel autogestionado del administrador: cuenta demo sin SMTP, CSV SAG, fichas y auditoría (`P08`, `P09`) | `RF10`, `RF11`, `RF12` (`I4: 23/25`) |

### 4.3 Arquitectura de la información y mapa del sitio (9 Pantallas `P01–P09`)

Jerarquía con **segregación estricta de espacios por rol desde el login (`P01`) y cambio de clave (`P02`)**: nunca existe ruta desde el flujo clínico (`P03–P07`) hacia Administración (`P08–P09`).

```mermaid
flowchart TB
    P01["P01 Login y Bloqueo 5x"] -- "debe_cambiar_clave = true" --> P02["P02 Cambio Clave Temporal"]
    P01 -- "usuario_salud" --> P03["P03 Inicio: Mis Casos"]
    P02 -- "usuario_salud" --> P03
    P01 -- "administrador (directo)" --> P08["P08 Admin: Cuenta Demo y Auditoría"]
    P02 -- "administrador" --> P08
    P08 <--> P09["P09 Admin: CSV SAG y Fichas pgvector"]
    P03 --> P04["P04 Triage: Gato + Tutor Ley 21.719"]
    P03 --> P06["P06 Ranking Diferencial y Fuentes"]
    P04 -- "Emergencia (P05-A)" --> P05["P05 Signos y Anamnesis (chips + RNF03)"]
    P04 -- "Consulta (P05-B)" --> P05
    P05 <--> P06
    P06 <--> P07["P07 Asistente RAG y Dosis SAG"]
    P07 --> P03
```

### 4.4 Prototipo Interactivo Implementado (`9 pantallas P01–P09`)

El prototipo interactivo navegable está construido en **HTML5 / CSS3 / JavaScript Vanilla** dentro de `/prototipo/index.html`, con 14 capturas de respaldo en `/prototipo/capturas/` (escritorio `1220 px` y móvil `412 px`):

| Código | Pantalla | Flujo / Rol | Elementos Clave Verificados en `/prototipo/index.html` |
|---|---|---|---|
| **P01** | Inicio de Sesión (`Login y Bloqueo 5x`) | Público | Formulario accesible (`<label for>`), selector de rol demo (`1 Admin + 1 Cuenta Demo`), alerta tras 5 intentos fallidos (sin recuperación por correo SMTP) |
| **P02** | Cambio Obligatorio de Clave Temporal | Autenticado (1.er ingreso / reseteo) | Validación de política mínima $\ge 12$ caracteres y redirección estricta según rol (`usuario_salud -> P03`, `administrador -> P08`) |
| **P03** | Inicio Clínico: Mis Casos en Terreno | `usuario_salud` | Listado de casos propios recientes clicables hacia `P06` y acceso directo a nuevo triage (`P04`) |
| **P04** | Triage del Caso (`Emergencia / Consulta`) | `usuario_salud` | Campos separados `tutor_nombre` y `tutor_contacto_cifrado` con aviso **Ley N° 21.719**, datos del felino y bifurcación a `P05-A` (Emergencia) o `P05-B` (Consulta) |
| **P05** | Signos y Anamnesis (`P05-A` / `P05-B`) | `usuario_salud` | 4 constantes vitales críticas con alerta normal/alterado, nota libre con badge **`Anonimización RNF03 activa antes de IA`** y **chips interactivos** de confirmación clínica obligatoria |
| **P06** | Ranking Diferencial y Fuentes | `usuario_salud` | Lista priorizada determinista con porcentajes de coincidencia, rótulo permanente `"Sugerencia — decisión del médico veterinario"` y cita bibliográfica de *Muñoz Rascón et al. (2015)* |
| **P07** | Asistente RAG y Calculadora de Dosis | `usuario_salud` | Chat RAG interactivo simulado restringido a fichas publicadas + negación fuera de base, y calculadora en `Decimal` con alerta visual de condición de venta SAG |
| **P08** | Administración: Cuenta Demo y Auditoría | `administrador` | Estado Activo/Bloqueado de la cuenta demo, acciones funcionales `Desbloquear Cuenta` y `Resetear Clave` (clave única en pantalla sin SMTP) y bitácora inmutable `auditoria`; sidebar oculta vistas clínicas |
| **P09** | Administración: CSV SAG y Fichas `pgvector` | `administrador` | Carga manual CSV del SAG (`SEC-010`) con validación simulada y tabla de versionado bibliográfico incluyendo fila `EN REVISIÓN` (`revisor_id != redactor_id`, botón publicar deshabilitado) |

### 4.5 Consistencia visual y responsive (Tokens reales WCAG 2.1 AA)

- **Paleta semántica:** Marca primaria `#0F766E` / `#0D9488` (contraste blanco $\ge 5{,}4{:}1$ en botones activos `#0F766E`), barra lateral `#0B192C`, superficie `#F1F5F9` / `#FFFFFF`, texto principal `#0F172A`, alerta crítica `#E11D48` / `#FFE4E6`, advertencia `#B45309` / `#FEF3C7` (contraste $\ge 5{,}0{:}1$), éxito `#047857` / `#D1FAE5` (contraste $\ge 5{,}4{:}1$).
- **Tipografía:** `Plus Jakarta Sans` (títulos `18–22 px`, cuerpo `14–16 px`) y `JetBrains Mono` (`11–13 px` para claves, dosis, registros SAG y citas).
- **Grilla y componentes:** unidad base `8 px`, padding estándar de tarjeta `20 px`, radios `8 px` / `12 px` / `16 px`, controles táctiles $\ge 44 \times 44\text{ px}$ y tablas administrativas envueltas en contenedores `overflow-x: auto` para móvil `412 px`.
- **Breakpoints:** `< 768 px` (1 columna + barra inferior táctil de navegación), `768–1024 px` (tablet), `> 1024 px` (escritorio `1220 px` con sidebar de `240 px`).

### 4.6 Retroalimentación de usuarios integrada al diseño

| Retroalimentación (encuesta $n = 11$ e iteración interna) | Decisión de diseño aplicada en `/prototipo/index.html` |
|---|---|
| Citar literatura: `4,5/5` | Cita bibliográfica exacta (*Muñoz Rascón et al., 2015, 2.ª ed., p. X*) en cada tarjeta de `P06` y respuesta de `P07` |
| Preocupación por dependencia excesiva (`9/11`) y responsabilidad legal (`7/11`) | Rótulo permanente `"Sugerencia"` y confirmación manual mediante chips interactivos en `P05` |
| Ingreso `< 2 min` (`3/11`) y `2 a 5 min` (`7/11`) | Bifurcación `P04` hacia `P05-A` Emergencia abreviada vs `P05-B` Consulta |
| Uso en computador (`9`) y celular (`8`) en terreno | Modo móvil `412 px` con barra inferior navegable, tablas responsivas y botones $\ge 44\text{ px}$ |
| Constantes normales de referencia visibles | Rangos felinos normales e indicadores color+texto (`NORMAL` / `ALERTA`) en `P05` |
| Revisión interna de usabilidad y WCAG AA (Sprint 2) | Separación estricta de sidebar por rol (`P08`–`P09`), separación de campos de tutor Ley N° 21.719 en `P04`, contraste AA $\ge 4{,}5{:}1$ y habilitación táctil de barra móvil |

**Protocolo de validación empírica pendiente para Sprint 4 (`PU-UX`, `10–13 dic`):** prueba cronometrada sobre el MVP integrado con al menos 3 profesionales/estudiantes avanzados de veterinaria ejecutando el flujo de emergencia (`< 2 min`) y consulta (`< 5 min`), bajo conducción de Francisco Cárcamo y Sebastián Ortega.

## 5. Acceptance Criteria

- **AC-UX-001:** Given `/prototipo/index.html`, When un usuario recorre `P01 -> P03 -> P04 -> P05 -> P06 -> P07` (o `P01 -> P08 <-> P09`), Then navega íntegramente tanto en escritorio (`1220 px`) como en móvil (`412 px`) sin enlaces rotos ni mezcla de roles en el sidebar.
- **AC-UX-002:** Given la versión móvil (`412 px`) y escritorio (`1220 px`), When se comparan, Then comparten paleta, tipografía y componentes táctiles $\ge 44\text{ px}$ con contraste WCAG AA $\ge 4{,}5{:}1$.
- **AC-UX-003:** Given una sugerencia en `P06` o respuesta en `P07`, When se despliega, Then incluye el rótulo `"Sugerencia"` y la fuente editorial citada.
- **AC-UX-004:** Given las mejoras internas del Sprint 2 y la prueba cronometrada `PU-UX` del Sprint 4, When concluyen, Then las observaciones quedan trazadas en evidencia documental.

## 6. Test Automation Strategy

Validación automatizada de contraste/accesibilidad con Lighthouse / axe DevTools entre Sprints 3 y 4 sobre el front-end React y pruebas cronometradas `PU-UX` en Sprint 4 (`10–13 dic`, `SCRUM-17`).

## 7. Rationale & Context

Los lineamientos priorizan rapidez operativa en terreno (`< 2 min` emergencia), trazabilidad científica (*Muñoz Rascón et al., 2015*), segregación visual de roles (`usuario_salud` vs `administrador`) y resguardo explícito de los datos del tutor bajo la Ley N° 21.719 sin entorpecer la atención clínica.

## 8. Dependencies & External Integrations

Prototipo construido en HTML5/CSS3/JS (`/prototipo/index.html`) y capturado vía headless Chrome en el Sprint 2; implementación final en React (`T09`, `T13`, `T15`) distribuida entre el Sprint 3 y el Sprint 4; acceso a 3 usuarios de prueba en el Sprint 4 (`PU-UX`).

## 9. Examples & Edge Cases

- Emergencia en terreno con una sola mano: controles principales alcanzables en barra inferior móvil $\ge 44\text{ px}$.
- Cuenta bloqueada al 5.° intento: `P01` muestra aviso claro para contactar al administrador sin revelar existencia de cuentas válidas ni depender de SMTP.
- Sin conexión: el front-end informa el estado de red (caché offline en PWA queda como *Could have*).
- Ficha en estado `EN REVISIÓN` en `P09`: el botón `"Publicar"` permanece deshabilitado hasta que un usuario distinto al redactor complete la validación clínica.

## 10. Validation Criteria

- Prototipo navegable completo en escritorio (`1220 px`) y móvil (`412 px`) incluido en `/prototipo/`.
- Cero referencias a "prototipo pendiente en Figma", "sin datos de tutores", "4 usuarios de salud" o "envío por correo SMTP".
- Cumplimiento verificado de contraste WCAG AA y separación estricta de rutas por rol.

## 11. Related Specifications

- `spec-architecture-vetassist.md`
- `spec-design-vetassist-seguridad.md`
- `spec-process-vetassist-planificacion.md`
- `spec-process-vetassist-plan-pruebas.md`
