---
title: Arquitectura 4+1 e infraestructura de VetAssist (diseño)
version: 1.0
date_created: 2026-11-16
last_updated: 2026-11-21
owner: Equipo VetAssist (Sebastián Ortega Auriol, Francisco Cárcamo)
tags: [architecture, 4+1, infrastructure, vetassist, sumativa-2]
---

# Introducción

Este documento especifica el **diseño** (cerrado íntegramente en el Sprint 2 `05-11` al `18-11-2026`, separando la etapa documental de los Sprints 1–2 del desarrollo del MVP en los Sprints 3–4) de la arquitectura de VetAssist según el paradigma 4+1 (ISO/IEC/IEEE 42010:2022) y sus necesidades de infraestructura. Forma parte de la Evaluación Sumativa 2 (Unidad 2, TIHV43), cuya fecha en plataforma AAI (`26-11-2026`) opera únicamente como recordatorio externo sin exposición.

> [!IMPORTANT]
> Todo el contenido deriva de `InformeVetAssist.docx` (Unidad 1), la Guía ABPRO Unidad 2 y las definiciones técnicas confirmadas del equipo al 21-11-2026.

## 1. Purpose & Scope

- **Propósito:** definir las vistas lógica, de desarrollo, de procesos, física y de escenarios, y justificar las tecnologías de infraestructura.
- **Alcance:** aplicación web de apoyo a la decisión clínica para gatos en terreno (RF01-RF12, RNF01-RNF07 del informe 1).
- **Fuera de alcance:** otras especies, agenda, facturación, receta electrónica, app móvil nativa y gestión comercial/acceso directo de tutores (en la tabla `pacientes` solo se almacenan `tutor_nombre` y `tutor_contacto_cifrado` con AES-256 vía `pgcrypto` bajo la Ley N° 19.628 y la Ley N° 21.719, invisibles al administrador y jamás enviados a la API de IA externa).
- **Audiencia:** el docente de la asignatura (stakeholder principal: Manuel Esteban Rojas Villarroel) y el equipo de desarrollo. Los veterinarios y enfermeros son **usuarios directos del sistema**; los tutores de mascotas son beneficiarios indirectos y titulares de sus datos mínimos de contacto (`tutor_nombre`, `tutor_contacto_cifrado` en BD bajo Ley N° 19.628 y Ley N° 21.719), sin acceso al sistema y excluidos de toda invocación a IA.

## 2. Definitions

| Término | Definición |
|---|---|
| CDSS | Sistema de apoyo a la decisión clínica |
| 4+1 | Modelo de vistas de Kruchten: lógica, desarrollo, procesos, física + escenarios |
| RAG | Generación aumentada por recuperación: la IA responde solo con fragmentos recuperados y cita fuente |
| Ficha | Resumen clínico de un cuadro felino redactado con palabras propias y cita bibliográfica (*Muñoz Rascón et al., 2015*) |
| Usuario de salud | Veterinario o enfermero en terreno (en campo o sin apoyo cercano) que opera la cuenta clínica demo del MVP; ambos perfiles tienen permisos idénticos |
| Administrador | Cuenta única de administración del MVP que carga el CSV del SAG y las fichas del libro, desbloquea/restablece la cuenta clínica y consulta la auditoría; no ve casos clínicos (`HTTP 403/404`) |
| Autogestionada | La app se opera desde sus pantallas de administración con 2 cuentas precargadas (`seed`) para el MVP (`1 cuenta administrador` + `1 cuenta demo usuario_salud`), sin depender de consolas de base de datos ni servidor SMTP externo |
| Triage | Clasificación inicial del caso: emergencia o consulta |
| pgvector | Extensión de PostgreSQL 16 para almacenar y buscar embeddings (`vector(1536)`) con índice HNSW |
| pgcrypto | Extensión criptográfica de PostgreSQL 16 para cifrado simétrico AES-256 (`pgp_sym_encrypt`) del contacto del tutor |

## 3. Requirements, Constraints & Guidelines

- **REQ-ARQ-001:** el sistema se organiza en 4 capas: cliente web, API de backend, base de datos híbrida y servicio de IA externo (informe 1, sección 4).
- **REQ-ARQ-002:** el ranking de diagnósticos (`MotorReglas`) y la calculadora de dosis (`CalculadoraDosis`) operan con lógica determinista y aritmética exacta `decimal.Decimal` (validación estricta `0.1 <= peso_kg <= 15.0`) en el backend; la IA generativa nunca decide ranking ni dosis (RNF04).
- **REQ-ARQ-003:** el acceso al proveedor de IA pasa por una capa intercambiable (`ProveedorIA` con segregación de responsabilidades hacia `ProveedorEmbeddings` y `ProveedorGeneracion` mediante el adaptador compuesto `AdaptadorOpenAIGemini`).
- **REQ-ARQ-004:** a la IA externa solo se envían signos clínicos y texto clínico saneado por regex; nunca se envían `tutor_nombre`, `tutor_contacto_cifrado` ni credenciales/identificadores de usuarios (Ley N° 21.719, RNF03, OWASP LLM02:2025).
- **REQ-ARQ-005:** la interfaz es responsive (celular y computador, RNF05).
- **REQ-ARQ-006:** todo el entorno se levanta en 4 contenedores con Docker Compose: `proxy` (`Caddy 2`, puerto `443`), `frontend` (`React`), `backend` (`FastAPI`) y `db` (`PostgreSQL 16 + pgvector + pgcrypto`).
- **REQ-ARQ-007:** la app es autogestionada para el MVP: el administrador (`1 cuenta seed`) desbloquea la cuenta clínica si se bloquea tras 5 intentos fallidos, restablece su clave temporal en pantalla (vigencia 24 h, `debe_cambiar_clave = true`, sin SMTP), carga el CSV del SAG y las fichas del libro y consulta la auditoría desde la web, sin ver casos clínicos ni pacientes (`HTTP 403/404`).
- **REQ-ARQ-008:** la carga de datos del SAG es manual mediante archivo CSV subido por el administrador (`SEC-010`, `UPSERT` por `registro_sag`, registrado en `cargas_datos`).
- **REQ-ARQ-009:** por tratarse de un MVP enfocado en profesionales en terreno (veterinario o enfermero sin apoyo cercano), el sistema opera con **2 cuentas precargadas (`seed`)**: **1 cuenta `administrador` y 1 cuenta demo `usuario_salud`** (sin autorregistro público ni servidor SMTP en el MVP; el escalamiento multi-usuario y notificaciones por correo en clínicas queda como evolución futura).
- **SEC-ARQ-001:** HTTPS/TLS 1.3 obligatorio en `Caddy 2` y salidas API; secretos fuera del código (ver `spec-design-vetassist-seguridad.md`).
- **CON-ARQ-001:** los equipos de desarrollo no poseen GPU local dedicada para LLMs, por lo que se consumen APIs externas desacopladas tras `ProveedorIA`.
- **CON-ARQ-002:** presupuesto académico: ejecución local en Docker Compose; despliegue en nube solo si el presupuesto lo permite.
- **CON-ARQ-003:** plazo máximo del proyecto: 17-12-2026 (Evaluación 4).
- **GUD-ARQ-001:** cada diagrama respeta el límite de nodos legibles y evita cruces ambiguos; si crece, se divide en vistas de detalle.
- **PAT-ARQ-001:** arquitectura en capas más patrón *Adapter* para el proveedor de IA (`ProveedorIA`) y *Repository* para el acceso a datos.

## 4. Interfaces & Data Contracts

### 4.1 Vista de escenarios: caso de uso cero (sistema general)

```mermaid
flowchart LR
    US(["Usuario de salud (veterinario o enfermero · cuenta demo)"])
    AD(["Administrador (1 cuenta · autogestión sin SMTP)"])
    IA(["Servicio de IA externo (OpenAI + Gemini 2.5 · sin PII)"])
    subgraph SIS["Sistema VetAssist"]
        CU1(["CU01 Iniciar sesión y cambiar clave temporal"])
        CU2(["CU02 Clasificar caso: emergencia o consulta"])
        CU3(["CU03 Registrar signos, anamnesis y tutor cifrado"])
        CU4(["CU04 Ver diagnósticos diferenciales con fuente"])
        CU5(["CU05 Consultar asistente de IA citado"])
        CU6(["CU06 Calcular dosis y ver condición de venta SAG"])
        CU7(["CU07 Gestionar y restablecer cuenta demo"])
        CU8(["CU08 Cargar, revisar y publicar fichas"])
        CU9(["CU09 Cargar CSV de medicamentos del SAG"])
        CU10(["CU10 Desbloquear cuenta bloqueada"])
        CU11(["CU11 Consultar auditoría inmutable"])
    end
    US --> CU1
    US --> CU2
    US --> CU3
    US --> CU4
    US --> CU5
    US --> CU6
    US -. "valida como revisor (revisor != redactor)" .-> CU8
    AD --> CU1
    AD --> CU7
    AD --> CU8
    AD --> CU9
    AD --> CU10
    AD --> CU11
    CU3 -. "interpreta texto libre (sin PII)" .-> IA
    CU4 -. "redacta explicación citada" .-> IA
    CU5 -. "conversa RAG sobre Muñoz Rascón et al. (2015)" .-> IA
    CU8 -. "genera embeddings vector(1536)" .-> IA
```

Mapa de trazabilidad: CU01=RF11; CU02=RF01; CU03=RF02-RF04 (Ley N° 21.719); CU04=RF05-RF07; CU05=RF08; CU06=RF09-RF10; CU07=RF11; CU08=RF12; CU09=RF10 (alimenta condición de venta SAG); CU10=RF11; CU11=RNF07.

### 4.2 Vista lógica: diagrama de clases

```mermaid
classDiagram
    class Usuario {
      +UUID id
      +String email
      +Rol rol
      +PerfilClinico perfil
      +Boolean activo
      +Boolean bloqueada
      +Boolean debeCambiarClave
      +int intentosFallidos
      +DateTime bloqueadoHasta
      +int tokenVersion
      +autenticar(clave) Boolean
    }
    class Paciente {
      +UUID id
      +String nombre
      +Sexo sexo
      +Date fechaNacimientoAprox
      +Boolean esterilizado
      +String tutorNombre
      +Bytes tutorContactoCifrado
    }
    class Caso {
      +UUID id
      +TipoCaso tipo
      +Decimal pesoKg
      +EstadoCaso estado
      +JSON anamnesis
      +agregarSigno(signo, valor, origen)
    }
    class Signo {
      +String codigo
      +String nombre
      +String sistema
    }
    class Enfermedad {
      +String codigo
      +String nombre
      +Boolean esEmergencia
    }
    class Ficha {
      +int version
      +EstadoFicha estado
      +String fuente
      +String pagina
      +UUID redactorId
      +UUID revisorId
    }
    class FragmentoFicha {
      +String texto
      +Vector~1536~ embedding
      +String modelo
    }
    class Sugerencia {
      +Decimal puntaje
      +int posicion
      +String explicacion
      +JSON citas
    }
    class Medicamento {
      +String registroSag
      +CondicionVenta condicionVenta
      +Boolean activo
    }
    class DosisReferencia {
      +String via
      +Decimal dosisMin
      +Decimal dosisMax
      +String unidad
    }
    class MotorReglas {
      +Decimal pesoMinKg
      +Decimal pesoMaxKg
      +rankear(caso) Sugerencia[]
    }
    class CalculadoraDosis {
      +calcular(pesoKg: Decimal, dosisRef: DosisReferencia) ResultadoDosis
    }
    class ServicioRAG {
      +Decimal umbralSimilitud
      +int topK
      +recuperar(consulta, enfermedades) FragmentoFicha[]
      +responder(pregunta, fragmentos) RespuestaCitada
    }
    class ProveedorIA {
      <<interface>>
      +embed(texto) Vector~1536~
      +generar(prompt, esquemaJson) Dict
    }
    class ProveedorEmbeddings {
      <<interface>>
      +embed(texto) Vector~1536~
    }
    class ProveedorGeneracion {
      <<interface>>
      +generar(prompt, esquemaJson) Dict
    }
    class RegistroAuditoria {
      +String accion
      +DateTime fecha
    }
    Usuario "1" --> "0..*" Caso : atiende
    Paciente "0..1" --> "0..*" Caso : tiene
    Caso "1" --> "0..*" Signo : registra
    Caso "1" --> "0..*" Sugerencia : genera
    Sugerencia "0..*" --> "1" Ficha : usa version
    Sugerencia "0..*" --> "1" Enfermedad : propone
    Enfermedad "1" --> "1..*" Ficha : describe
    Ficha "1" --> "1..*" FragmentoFicha : contiene
    Medicamento "1" --> "0..*" DosisReferencia : tiene
    MotorReglas ..> Sugerencia : crea
    CalculadoraDosis ..> DosisReferencia : usa
    ServicioRAG ..> FragmentoFicha : recupera
    ServicioRAG ..> ProveedorIA : usa
    ProveedorIA ..|> ProveedorEmbeddings
    ProveedorIA ..|> ProveedorGeneracion
    Usuario "0..1" --> "0..*" RegistroAuditoria : genera
```

> [!NOTE]
> `CalculadoraDosis.calcular()` valida `0.1 <= pesoKg <= 15.0` en `Decimal` y retorna `ResultadoDosis` (`resultadoMin: Decimal`, `resultadoMax: Decimal`, `formula`, `fuente`, `condicionVenta`). `ServicioRAG` fija por defecto `umbralSimilitud = Decimal("0.75")` (calibrable sobre el dataset de ~20 preguntas) y `topK = 5`, con validación programática de los `fragmento_id` devueltos por el LLM.

### 4.3 Vista de desarrollo: diagrama de componentes

```mermaid
flowchart TB
    subgraph FE["Front-end React (JavaScript)"]
        UI["Pantallas P01-P09: login, triage, anamnesis, resultados, asistente, dosis, admin"]
        CL["Cliente HTTP y manejo de sesión"]
    end
    subgraph BE["Backend Python 3.12 + FastAPI"]
        API["Routers REST (auth, pacientes, casos, sugerencias, chat, dosis, medicamentos, admin)"]
        SEG["Seguridad: JWT (PyJWT), Argon2id, RBAC, Validador Pydantic y CSV SAG (SEC-010)"]
        DOM["Dominio determinista: MotorReglas, CalculadoraDosis (Decimal), Triage"]
        RAGC["ServicioRAG + Filtro PII/Regex (RNF03) + Validador de Citas"]
        ADP["Adaptador ProveedorIA (OpenAI text-embedding-3-small + Gemini 2.5 Flash)"]
        REP["Repositorios (SQLAlchemy 2.x + pgcrypto) y migraciones (Alembic)"]
    end
    subgraph DB["PostgreSQL 16 + pgvector + pgcrypto + JSONB"]
        TAB["18 tablas relacionales + tutor_contacto_cifrado AES-256"]
        VEC["Fragmentos con embeddings HNSW"]
    end
    EXT["APIs IA externas (OpenAI Embeddings + Google Gemini 2.5 Flash · sin PII)"]
    CSV["Archivo CSV SAG (carga manual admin SEC-010)"]
    UI --> CL
    CL -- "HTTPS JSON" --> API
    CSV -- "Upload admin (SEC-010)" --> API
    API --> SEG
    API --> DOM
    API --> RAGC
    DOM --> REP
    RAGC --> REP
    RAGC --> ADP
    ADP -- "HTTPS (TLS)" --> EXT
    REP --> TAB
    REP --> VEC
```

### 4.4 Vista de procesos: diagramas BPMN (notación simplificada en carriles)

**BPMN 1. Caso clínico: triage, anamnesis y ranking**

```mermaid
flowchart LR
    subgraph U["Carril: Usuario de salud (terreno)"]
        A(("Inicio")) --> B["Inicia sesión (P01)"]
        B --> C["Registra paciente/tutor cifrado y elige Emergencia o Consulta (P04)"]
        C --> D{"¿Emergencia?"}
        D -- "Sí" --> E["Cuestionario abreviado de emergencia (P05-A)"]
        D -- "No" --> F["Anamnesis guiada o texto libre (P05-B)"]
        F --> G["Revisa y confirma signos"]
        K["Revisa sugerencias, citas y advertencia (P06)"] --> Z((("Fin")))
    end
    subgraph S["Carril: Sistema (backend FastAPI)"]
        H["Valida Pydantic, cifra tutor (pgcrypto) y filtra PII"] --> I["Calcula ranking determinista con MotorReglas (< 3 s)"]
        I --> J["Recupera fragmentos publicados y redacta explicación (timeout acotado con fallback a citas literales)"]
    end
    E --> H
    G --> H
    J --> K
```

> [!NOTE]
> Para garantizar `RNF01` (`p95 < 3 s`) en `POST /casos/{id}/sugerencias`, el ranking determinista + recuperación de fragmentos `publicada` de *Muñoz Rascón et al. (2015)* se entrega inmediatamente desde PostgreSQL; la redacción explicativa con `Gemini 2.5 Flash` aplica un *timeout* acotado y degradación controlada mostrando directamente los fragmentos literales citados si el LLM demora o no responde.

**BPMN 2. Asistente de IA con RAG (sin respaldo = no responde)**

```mermaid
flowchart LR
    subgraph U["Usuario de salud"]
        A(("Inicio")) --> B["Escribe pregunta de seguimiento"]
        R["Lee respuesta con cita (Muñoz Rascón et al., 2015) o aviso de falta de respaldo"] --> Z((("Fin")))
    end
    subgraph S["Backend (ServicioRAG + Filtro PII)"]
        C["Valida Pydantic, anti-prompt-injection (LLM01) y excluye PII tutor (RNF03)"] --> D["Genera embedding OpenAI text-embedding-3-small (1536 dims)"]
        D --> E["Busca top-5 en pgvector WHERE estado='publicada' AND modelo_activo"]
        E --> F{"¿Similitud >= 0.75?"}
        F -- "No" --> G["Responde: no tengo información respaldada"]
        F -- "Sí" --> H["Gemini 2.5 Flash (temp <= 0.2) + validación de fragmento_id en backend"]
    end
    B --> C
    G --> R
    H --> R
```

**BPMN 3. Autogestión de cuentas demo precargadas (bloqueo, desbloqueo y restablecimiento sin SMTP)**

```mermaid
flowchart LR
    subgraph AD["Administrador (1 cuenta seed)"]
        U1["Visualiza cuenta bloqueada en P08"] --> U2["Desbloquea o genera clave temporal única en pantalla (sin SMTP)"]
    end
    subgraph SS["Sistema (FastAPI + Argon2id + Auditoría)"]
        L{"¿5 intentos fallidos?"}
        L -- "Sí" --> M["Marca bloqueada = true, audita y muestra 'Contacte al administrador'"]
        U2 --> V["Limpia bloqueada o persiste hash Argon2id (expira 24 h, debe_cambiar_clave = true) y audita"]
    end
    subgraph US["Usuario de salud (1 cuenta demo seed)"]
        H["Intenta ingresar en P01 y falla"]
        E["Ingresa con clave temporal en P01"] --> F["Cambio obligatorio en P02"]
        F --> G((("Cuenta activa")))
    end
    H --> L
    M -. "aviso en UI / fuera de banda" .-> U1
    V -. "entrega clave temporal única" .-> E
```

> [!NOTE]
> Las 2 cuentas iniciales del MVP (`1 administrador` y `1 cuenta demo usuario_salud`) vienen precargadas por script `seed` con hash `Argon2id`, sin autorregistro público ni servidor SMTP. Si el administrador restablece la contraseña en `P08`, la clave temporal (vigencia `24 h`, `debe_cambiar_clave = true`) se muestra una única vez en pantalla para su entrega controlada. Si la cuenta única de administrador se bloquea tras 5 intentos fallidos, se libera automáticamente tras `15 minutos` y dispone de un comando CLI administrativo en el contenedor `backend`.

**BPMN 4. Cargas de datos por el administrador (CSV del SAG y base de conocimiento)**

```mermaid
flowchart LR
    subgraph AD["Administrador"]
        A(("Inicio")) --> B["Elige carga: CSV del SAG o ficha Muñoz Rascón et al. (2015)"]
        B --> C["Sube archivo CSV o ficha en borrador"]
        R["Revisa informe de carga / publicación"] --> Z((("Fin")))
    end
    subgraph SS["Sistema"]
        D["Valida tamaño <= 5 MB, UTF-8, columnas y SEC-010"] --> E{"¿Válido?"}
        E -- "No" --> F["Rechaza filas con error y registra en cargas_datos"]
        E -- "Sí (SAG)" --> G["Tabla temporal y UPSERT por registro_sag"]
        E -- "Sí (ficha)" --> H["Estado en_revision; usuario_salud valida como revisor (revisor_id != redactor_id)"]
        H --> I["Al publicar genera fragmentos y embeddings vector(1536)"]
        G --> J["Informe: filas leídas, cargadas y con error"]
        I --> J
    end
    C --> D
    F --> R
    J --> R
```

> [!NOTE]
> Las columnas exactas del archivo CSV oficial del SAG se validan contra la estructura acordada para ingesta (`SEC-010`, rechazando fórmulas `=`, `+`, `-`, `@`, `\t`, `\r` en `cargas_datos.errores`). La regla clínica `revisor_id ≠ redactor_id` se garantiza en PostgreSQL permitiendo que la cuenta `usuario_salud` (distinta del `administrador` redactor) valide técnicamente la ficha en `en_revision` antes de pasar a `publicada`.

### 4.5 Vista física (despliegue)

```mermaid
flowchart TB
    NAV["Navegador del usuario (escritorio 1220 px o móvil en terreno 412 px)"]
    subgraph HOST["Host Docker Compose (red interna aislada)"]
        PROXY["proxy: Caddy 2 (TLS 1.3) - único puerto externo 443"]
        FRONT["frontend: React compilado - puerto 80 interno"]
        BACK["backend: FastAPI + Uvicorn - puerto 8000 interno"]
        PG[("db: PostgreSQL 16 + pgvector + pgcrypto + JSONB - puerto 5432 interno - volumen cifrado")]
    end
    IAX["APIs IA externas (OpenAI text-embedding-3-small + Google Gemini 2.5 Flash · sin PII)"]
    NAV -- "HTTPS (TLS 1.3)" --> PROXY
    PROXY --> FRONT
    PROXY -- "/api" --> BACK
    BACK --> PG
    BACK -- "HTTPS con API key (sin datos de tutor)" --> IAX
```

- Solo `proxy` (`Caddy 2`, TLS 1.3) expone el puerto `443` al exterior; `frontend` (`:80`), `backend` (`:8000`) y `PostgreSQL 16` (`:5432`) permanecen aislados en la red interna de Docker Compose.
- El servidor proxy inverso confirmado es **Caddy 2 (TLS 1.3)** en el puerto `443`; el MVP no utiliza servidor SMTP externo (las notificaciones por correo quedan para evolución multi-clínica futura).

### 4.6 Tecnologías de infraestructura y justificación

| Componente | Elección | Justificación | Necesidad futura |
|---|---|---|---|
| Front-end | React (JavaScript) + CSS Responsive | SPA única adaptada a escritorio en consulta (`1220 px`) y móvil en terreno (`412 px`, RNF05) | PWA con caché offline parcial para zonas rurales sin cobertura (Could have) |
| Backend | Python 3.12 + FastAPI + Uvicorn + Pydantic + SQLAlchemy 2.x + Alembic | Validación estricta de esquemas, OpenAPI automático, aritmética `Decimal` determinista y migraciones versionadas (RNF06) | Escalado horizontal multi-worker y cola asíncrona para indexación masiva |
| Base de datos | PostgreSQL 16 + `pgvector` + `pgcrypto` + `JSONB` | Unifica integridad ACID relacional (18 tablas), documentos `JSONB` (GIN), búsqueda vectorial HNSW (`vector(1536)`) y cifrado AES-256 de columna para contacto del tutor | Base gestionada en nube, respaldos cifrados automatizados y réplicas de lectura |
| Proxy inverso y Red | Caddy 2 (TLS 1.3) + Docker Compose (4 contenedores) | Terminación HTTPS única en `:443`, cabeceras HSTS/CSP y despliegue reproducible sin costo para las 2 cuentas demo `seed` del MVP | WAF gestionado y orquestación en nube (Kubernetes / ECS) si escala |
| IA (API Externa) | OpenAI `text-embedding-3-small` (`1536` dims) + Google `Gemini 2.5 Flash` (vía `ProveedorIA`) | Los equipos no disponen de GPU local (`CON-ARQ-001`); `ProveedorIA` desacopla embeddings y generación evitando acoplamiento de dominio | Modelos dedicados con SLA clínico y acuerdos de cero retención/entrenamiento |
| Control de versiones | Git con ramas, revisión cruzada y `gitleaks` | Trazabilidad y prevención de fuga de secretos (RNF06) | Pipeline CI/CD automatizado |
| Gestión | Jira Cloud (Scrumban: tablero WIP + 4 Sprints fijos de 14 días) | Seguimiento continuo sincronizado con 4 Sprints (`22-10` al `16-12-2026`) e hitos INACAP (`05-11`, `26-11`, `15-12`, `17-12-2026`) | Integración automática de commits y despliegues |

Necesidades futuras generales: gestor de secretos dedicado, servidor SMTP transaccional para clínicas multi-usuario, observabilidad centralizada (logs/métricas), respaldos automáticos cifrados y licenciamiento editorial de contenido clínico.

## 5. Acceptance Criteria

- **AC-001:** Given un caso con signos confirmados, When el usuario solicita sugerencias, Then el ranking lo calcula `MotorReglas` en el backend con reglas deterministas y cada sugerencia muestra su fuente.
- **AC-002:** Given una pregunta cuya similitud coseno en `pgvector` es `< 0.75` o sin fichas `publicada`, When `ServicioRAG` la procesa, Then responde que no tiene información respaldada (0 citas inventadas).
- **AC-003:** Given los 4 contenedores de Docker Compose levantados, When se escanean los puertos externos, Then solo el puerto `443` de `Caddy 2` responde desde el exterior.
- **AC-004:** Given que se cambia el proveedor de IA, When se reemplaza el adaptador bajo `ProveedorIA`, Then el dominio determinista no requiere cambios.
- **AC-005:** Given un paciente con `tutor_nombre` y `tutor_contacto_cifrado` almacenados bajo Ley N° 21.719, When se invoca cualquier método de `ProveedorIA`, Then ningún campo ni patrón PII del tutor aparece en el payload enviado al proveedor externo.

## 6. Test Automation Strategy

Ver `spec-process-vetassist-plan-pruebas.md`. Las pruebas de arquitectura (`AC-003` a `AC-005`) se verifican revisando `docker-compose.yml`, el escaneo OWASP ZAP y pruebas de integración en contenedor (`Sprint 3` continuo y corrida formal en `Sprint 4`, `10–13 dic`).

## 7. Rationale & Context

- Se mantienen reglas fijas (`MotorReglas`, `CalculadoraDosis` en `Decimal`) porque un error clínico o aritmético compromete la seguridad del paciente.
- La IA generativa se restringe exclusivamente a interpretar texto libre (con confirmación clínica obligatoria), calcular embeddings, explicar sugerencias y conversar sobre fragmentos `publicada` de *Muñoz Rascón et al. (2015)* (`temperature <= 0.2`, validación de `fragmento_id`).
- En `pacientes` se guardan exclusivamente `tutor_nombre` y `tutor_contacto_cifrado` (cifrado AES-256 con `pgcrypto`, inaccesible al administrador por RBAC), cumpliendo Ley N° 19.628 y Ley N° 21.719, y excluyéndolos estructuralmente + mediante regex antes de cualquier llamada a la API de IA externa (`RNF03`).
- La app opera en el MVP con 2 cuentas precargadas (`1 administrador` + `1 cuenta demo usuario_salud` en terreno), sin autorregistro ni servidor SMTP.

### 7.1 Registro de cambios informados respecto al Informe 1 (Unidad 1)

1. **Enfoque de uso en terreno y cuentas demo para el MVP (RF11):** diseñada para un veterinario o enfermero en terreno sin apoyo cercano. Opera con **2 cuentas precargadas (`1 administrador` + `1 cuenta demo usuario_salud`)** sin autorregistro público ni servidor SMTP en el MVP.
2. **Privacidad del tutor bajo Ley N° 19.628 y Ley N° 21.719 (RNF03 y BD):** se incorporan `tutor_nombre` y `tutor_contacto_cifrado (bytea AES-256 con pgcrypto)` en `pacientes`, restringidos al rol `usuario_salud` y excluidos de toda invocación a la API externa de IA.
3. **Stakeholders vs. Usuarios:** el stakeholder principal es el docente de la asignatura; los veterinarios y enfermeros son los usuarios directos; los tutores son titulares indirectos de sus datos de contacto.
4. **Autogestión del Administrador (RF10, RF11, RF12):** gestiona desde la web (sin ver casos clínicos) la carga CSV del SAG (`SEC-010`, `UPSERT` por `registro_sag`), fichas bibliográficas de *Muñoz Rascón et al. (2015)*, desbloqueo/restablecimiento de la cuenta clínica demo y auditoría.
5. **Cadencia Scrum de 4 Sprints de 14 días e hitos recordatorios externos INACAP:** 4 iteraciones exactas de 2 semanas (`22-10..04-11` y `05-11..18-11` para Documentación/Diseño/Prototipo; `19-11..02-12` y `03-12..16-12-2026` para Desarrollo MVP y Pruebas QA), independientes de los recordatorios académicos externos (`05-11`, `26-11`, `15-12` y `17-12`).
6. **Stack tecnológico confirmado:** **OpenAI `text-embedding-3-small` (`1536` dims)** y **Google `Gemini 2.5 Flash`** tras `ProveedorIA`, junto con **`Caddy 2 (TLS 1.3)`**, **PostgreSQL 16 + `pgvector` + `pgcrypto` + `JSONB`**, `SQLAlchemy 2.x`, `Alembic`, `Pydantic`, **`argon2-cffi`**, **`PyJWT`**, `pytest`, `k6` y `OWASP ZAP`.

## 8. Dependencies & External Integrations

| Dependencia | Estado |
|---|---|
| API de embeddings (`OpenAI text-embedding-3-small`, `1536` dims) | Confirmado (aprovisionamiento de API key en Sprint 3) |
| API de generación (`Google Gemini 2.5 Flash`) | Confirmado (aprovisionamiento de API key en Sprint 3) |
| Registro de medicamentos del SAG | Confirmado (carga manual por archivo CSV subido por el administrador vía `SEC-010`) |
| Libro de referencia de medicina felina | Confirmado: *Muñoz Rascón, P., Morgaz Rodríguez, J., y Galán Rodríguez, A. (2015). Manual clínico del perro y el gato (2.ª ed., secciones felinas). Elsevier España* |
| Proxy inverso HTTPS | Confirmado: `Caddy 2 (TLS 1.3)` en contenedor `proxy:443` |
| Imagen PostgreSQL | `pgvector/pgvector:pg16` con extensiones `vector` y `pgcrypto` |

## 9. Examples & Edge Cases

- El proveedor de IA no responde o supera el timeout: `MotorReglas` sigue entregando el ranking determinista y las citas literales desde PostgreSQL; el chat devuelve error controlado sin inventar datos.
- Prompt injection o JSON inválido desde el LLM (`OWASP LLM01/LLM05`): rechazado por validación Pydantic y lista blanca de `fragmento_id` recuperados.
- Texto libre con teléfonos/correos/RUT: sanitizado por filtro regex antes de invocar `ProveedorIA`, además de excluir estructuralmente los atributos del tutor de `Paciente`.
- Caso de emergencia sin anamnesis completa: el flujo abreviado `P05-A` permite avanzar con las constantes críticas (`RF02`).
- Pérdida de conectividad en terreno: el modo offline queda como *Could have* para evolución PWA.

## 10. Validation Criteria

- Los 5 diagramas 4+1 (`diag-01` a `diag-04`) se corresponden con RF01-RF12, carecen de restos SMTP y pasan verificación geométrica (`0` errores).
- Cada tecnología tiene justificación y evolución futura.
- Todas las definiciones de cuentas, tutor (Ley N° 21.719), Proxy Caddy 2 y modelos OpenAI/Gemini están cerradas y coherentes con los specs hermanos.

## 11. Related Specifications

- `spec-data-vetassist-modelo.md`
- `spec-design-vetassist-seguridad.md`
- `spec-process-vetassist-plan-pruebas.md`
- `spec-process-vetassist-planificacion.md`
- `spec-design-vetassist-ux.md`

---

# Anexo: Trazabilidad con la rúbrica de la Unidad 2

| Criterio (puntos) | Cubierto en | Estado |
|---|---|---|
| 2.1.4.8 Entidades, relaciones, integridad referencial, PK/FK (10) | `spec-data-vetassist-modelo.md` §4.1-4.3 | Cubierto (diseño de 18 tablas) |
| 2.1.5.10 Autenticación y autorización por roles y perfiles (10) | `spec-design-vetassist-seguridad.md` §3.1, §4.1-4.2; flujo en §4.4 (BPMN 3) | Cubierto (diseño: 2 cuentas seed MVP — 1 admin + 1 cuenta demo `usuario_salud` — bloqueo/desbloqueo sin SMTP) |
| 2.1.5.11 Amenazas comunes y mitigación (10) | `spec-design-vetassist-seguridad.md` §4.3 | Cubierto (OWASP Top 10 2021 + OWASP LLM Top 10 2025) |
| 2.1.5.12 Estándares de codificación segura (10) | `spec-design-vetassist-seguridad.md` §4.4 | Cubierto (diseño incl. `pgcrypto` AES-256 y `SEC-010`) |
| 2.1.6.13 Pruebas unitarias, funcionales, integración y rendimiento (10) | `spec-process-vetassist-plan-pruebas.md` §4 | Diseño completo (`PU`, `PF`, `PI`, `PR`, `PS`); ejecución continua en Sprint 3 y corrida formal en Sprint 4 (`03–16 dic`) |
| 2.1.1.1 Actividades, fases, plazos y responsables (5) | `spec-process-vetassist-planificacion.md` §4.1 | Cubierto (4 Sprints y cronograma `T01–T19` sincronizado con Jira) |
| 2.1.1.2 Dependencias y prioridades (5) | `spec-process-vetassist-planificacion.md` §4.1-4.2 | Cubierto (ruta crítica sin solapes) |
| 2.1.2.3 Vistas 4+1 (5) | Este documento §4.1-4.5 | Cubierto |
| 2.1.2.4 Tecnologías de infraestructura, justificadas y con necesidades futuras (5) | Este documento §4.6 | Cubierto |
| 2.1.3.5 Prototipo interactivo funcional (5) | `spec-design-vetassist-ux.md` §4.4 y `/prototipo/index.html` | **Cubierto** (prototipo interactivo HTML/CSS/JS de 9 pantallas implementado) |
| 2.1.3.6 Consistencia visual y responsive (5) | `spec-design-vetassist-ux.md` §3, §4.5 | **Cubierto** (tokens WCAG AA y vista móvil 412 px + escritorio 1220 px) |
| 2.1.3.7 Retroalimentación de usuarios integrada (5) | `spec-design-vetassist-ux.md` §4.6 | Encuesta ($n=11$) e iteración interna sobre prototipo integradas; validación cronometrada `PU-UX` con 3 usuarios externos en Sprint 4 |
| 2.1.4.9 Bases estructuradas y no estructuradas, con ejemplos (5) | `spec-data-vetassist-modelo.md` §4.4 | Cubierto (SQL + JSONB + `pgvector` + `pgcrypto`) |
| 2.1.6.14 Herramientas automatizadas y manuales (5) | `spec-process-vetassist-plan-pruebas.md` §4.3 | Cubierto |
| 2.1.6.15 Responde preguntas (5) | - | No aplica: entrega Sumativa 2 sin exposición oral |
