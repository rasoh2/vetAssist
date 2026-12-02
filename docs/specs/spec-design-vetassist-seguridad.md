---
title: Roles, autenticación, amenazas y codificación segura de VetAssist (diseño)
version: 1.0
date_created: 2026-11-16
last_updated: 2026-11-21
owner: Equipo VetAssist (Sebastián Ortega Auriol, Francisco Cárcamo)
tags: [design, security, owasp, rbac, ley-21719, vetassist, sumativa-2]
---

# Introducción

Especifica el diseño de seguridad de VetAssist: roles y privilegios, políticas de autenticación y autorización, amenazas comunes con su mitigación, protección de datos personales del tutor (Leyes N° 19.628 y N° 21.719) y estándares de codificación segura. Referencias normativas: **OWASP Top 10 (2021)** y **OWASP Top 10 for Large Language Model Applications (2025)**.

## 1. Purpose & Scope

Cubre los criterios de rúbrica `2.1.5.10`, `2.1.5.11` y `2.1.5.12` (10 puntos cada uno). Aplica al backend FastAPI, front-end React, base de datos PostgreSQL 16 (`pgvector` + `pgcrypto`), proxy `Caddy 2` e integración con APIs de IA (`OpenAI` y `Google Gemini 2.5 Flash`).

## 2. Definitions

| Término | Definición |
|---|---|
| RBAC | Control de acceso basado en roles |
| JWT | Token firmado de sesión (`PyJWT`, almacenado en cookie `HttpOnly`) |
| Prompt injection | Instrucciones maliciosas dentro de un texto que buscan manipular al LLM (`OWASP LLM01:2025`) |
| Menor privilegio | Cada rol posee únicamente los permisos necesarios para su función |
| `SEC-010` | Estándar de validación anti-inyección CSV y control de archivos cargados por el administrador |

## 3. Requirements, Constraints & Guidelines

### 3.1 Roles y perfiles (secuencia ordenada `REQ-SEG-001` a `REQ-SEG-007`)

- **REQ-SEG-001:** existen 2 roles: `usuario_salud` (veterinario o enfermero en terreno) y `administrador`. Por tratarse de un MVP, el sistema inicia con **2 cuentas precargadas (`seed`)**: **1 cuenta `administrador` y 1 cuenta demo `usuario_salud`** (escalable en futuras clínicas a múltiples cuentas).
- **REQ-SEG-002:** no existe autorregistro ni acceso anónimo; toda ruta, salvo `POST /auth/login`, exige autenticación.
- **REQ-SEG-003:** la app es autogestionada sin servidor SMTP: las 2 cuentas iniciales vienen precargadas por script `seed` con hash `Argon2id`, y el administrador puede desbloquear o restablecer la clave temporal de la cuenta demo desde el panel `P08` (desplegada una única vez en pantalla, vigencia `24 h`, cambio forzado en `P02`).
- **REQ-SEG-004:** las cuentas nunca se eliminan físicamente (`activo = false`), conservando la trazabilidad histórica en `auditoria`.
- **REQ-SEG-005:** el administrador puede desde la web: desbloquear la cuenta clínica bloqueada, restablecer su clave temporal (sin SMTP), activar/desactivar cuentas futuras, subir el CSV del SAG, cargar/publicar fichas de *Muñoz Rascón et al. (2015)* tras validación clínica y consultar la auditoría. **No accede ni a casos clínicos ni a datos de tutores (`HTTP 403/404`).**
- **REQ-SEG-006:** `veterinario` y `enfermero` en terreno poseen **exactamente los mismos permisos operativos**; su `perfil_clinico` se registra exclusivamente para auditoría.
- **REQ-SEG-007:** existe **un único administrador**. Si su cuenta acumula 5 intentos fallidos de inicio de sesión, se bloquea temporalmente por `15 minutos` (liberación automática) y cuenta con un comando CLI de recuperación de emergencia en el contenedor Docker (sin depender de servidor SMTP).

**Matriz de privilegios y responsabilidades:**

| Función | Anónimo | Usuario de salud (`veterinario` / `enfermero`, cuenta demo MVP) | Administrador (`1 cuenta seed`) |
|---|---|---|---|
| Iniciar sesión (`P01`) | Sí (con *rate limit*) | Sí | Sí |
| Cambiar propia clave (`P02` / perfil) | No | Sí | Sí |
| Registrar paciente y datos cifrados del tutor (Ley N° 21.719) | No | Sí (solo propios) | No (`HTTP 403`) |
| Crear/ver casos clínicos, ranking, fuentes y asistente RAG | No | Sí (solo los propios; `404` ante ajenos) | No (`HTTP 403/404`) |
| Calculadora de dosis y condición de venta SAG | No | Sí | No (`HTTP 403`) |
| Activar/desactivar cuenta demo | No | No | Sí |
| Desbloquear cuenta bloqueada y restablecer clave temporal | No | No | Sí (clave única en pantalla, sin SMTP) |
| Cargar CSV de medicamentos del SAG (`SEC-010`) | No | No | Sí |
| Cargar y publicar fichas bibliográficas (*Muñoz Rascón et al., 2015*) | No | Sí — valida ficha `en_revision` (`revisor_id ≠ redactor_id`) | Sí — redacta, versiona y publica tras revisión clínica |
| Consultar auditoría inmutable | No | No | Sí (solo lectura) |

### 3.2 Requisitos de seguridad (`SEC-001` a `SEC-010`)

- **SEC-001 (autenticación):** contraseñas con hash **`Argon2id`** (`argon2-cffi`) y sal aleatoria por usuario; longitud mínima de 12 caracteres; ninguna clave (ni definitiva ni temporal) se almacena jamás en texto plano.
- **SEC-002 (bloqueo y fuerza bruta):** tras 5 intentos fallidos consecutivos, la cuenta demo `usuario_salud` queda **`bloqueada = true` hasta que el administrador la desbloquee desde `P08`**; la cuenta única de administrador se bloquea por 15 minutos con liberación automática y dispone de comando CLI local en el contenedor Docker (sin servidor SMTP). Rate limiting en `/auth/login` (`slowapi`) y respuesta de error genérica.
- **SEC-003 (sesión):** token JWT de acceso de vida corta (`15 min`) más *refresh token* (`8 h`) en cookies `HttpOnly`, `Secure`, `SameSite=Strict` con token anti-CSRF en mutaciones. Al ejecutar `POST /auth/logout`, `/auth/cambiar-clave`, bloqueo o restablecimiento de clave, se incrementa `usuarios.token_version` en PostgreSQL para invalidar de inmediato cualquier *refresh token* previo sin ampliar las 18 tablas del modelo.
- **SEC-004 (autorización):** verificación RBAC centralizada como dependencia de FastAPI en cada endpoint y comprobación estricta de propiedad (`caso.usuario_id == actual.id`, `paciente.creado_por == actual.id`, devolviendo `404` ante recursos ajenos).
- **SEC-005 (clave temporal):** cuando el administrador genera una clave temporal en `P08`, solo se almacena su hash `Argon2id` con expiración de `24 h` y `debe_cambiar_clave = true`; mientras siga activa, toda ruta distinta de `/auth/cambiar-clave` responde `403`.
- **SEC-006 (transporte y cabeceras):** terminación HTTPS/TLS 1.3 obligatoria en `Caddy 2` con cabeceras `Strict-Transport-Security`, `Content-Security-Policy`, `X-Content-Type-Options: nosniff` y `X-Frame-Options: DENY`.
- **SEC-007 (secretos):** llaves API de OpenAI/Gemini, secreto JWT y llave simétrica de `pgcrypto` inyectados únicamente por variables de entorno fuera de Git.
- **SEC-008 (privacidad Ley N° 19.628 / N° 21.719 y `RNF03`):** en `pacientes` se almacenan exclusivamente `tutor_nombre (text)` protegido por RBAC/TLS y `tutor_contacto_cifrado (bytea)` cifrado con `pgcrypto` (`pgp_sym_encrypt`, AES-256), ambos inaccesibles para el administrador (`403/404`). Ningún atributo del tutor se incluye en el payload enviado a la API de IA; el texto libre se sanea adicionalmente por regex antes de invocar `ProveedorIA`.
- **SEC-009 (auditoría):** tabla `auditoria` inmutable (trigger `BEFORE UPDATE OR DELETE OR TRUNCATE` + `REVOKE`) registrando usuario, `perfil_clinico`, acción, entidad, `request_id` y fecha, sin registrar nunca contraseñas, tokens ni datos de contacto del tutor.
- **SEC-010 (cargas CSV del SAG):** únicamente accesible para `administrador`; valida extensión `.csv`, tipo MIME, tamaño máximo `5 MB`, codificación `UTF-8` y esquema exacto de columnas. Cualquier celda cuyo texto (tras `lstrip()`) comience con `=`, `+`, `-`, `@`, `\t` o `\r` es **rechazada** durante la ingesta, registrada en `cargas_datos.errores` y nunca insertada (si se exportara a CSV en el futuro, además se neutraliza con prefijo `'`). Los archivos de fichas pasan igualmente por control de tamaño/UTF-8.
- **CON-SEG-001:** MFA queda fuera del alcance del MVP (mejora futura).

## 4. Interfaces & Data Contracts

### 4.1 Política de autenticación (flujo)

```mermaid
sequenceDiagram
    participant U as Usuario (Terreno / Admin)
    participant F as Front-end React
    participant B as Backend FastAPI (PyJWT + Argon2id)
    participant D as PostgreSQL 16
    U->>F: Email y clave en P01
    F->>B: POST /auth/login (HTTPS Caddy 2)
    B->>D: Busca usuario activo/no bloqueado y verifica hash Argon2id
    D-->>B: Usuario, rol, bloqueada, debe_cambiar_clave, token_version
    alt credenciales válidas y no bloqueada
        B-->>F: Cookies HttpOnly JWT (15m) + Refresh (8h, token_version)
    else inválidas o bloqueada
        B-->>F: 401 genérico (o aviso contactar admin al 5° fallo) + INSERT auditoria
    end
```

### 4.2 Política de autorización completa (todos los endpoints del sistema)

| Endpoint | Método | Roles permitidos | Regla adicional y control |
|---|---|---|---|
| `/auth/login` | POST | Público (anónimo) | Rate limiting (`slowapi`), bloqueo tras 5 fallos |
| `/auth/refresh` | POST | Autenticado | Verifica cookie `HttpOnly` y coincidencia con `usuarios.token_version` |
| `/auth/logout` | POST | Autenticado | Incrementa `usuarios.token_version`, revoca cookies y audita |
| `/auth/cambiar-clave` | POST | Autenticado | Obligatorio si `debe_cambiar_clave = true`; incrementa `token_version` |
| `/pacientes`, `/pacientes/{id}` | POST, GET, PATCH | `usuario_salud` | `creado_por = usuario.id`; cifra `tutor_contacto_cifrado` con `pgcrypto` AES-256; Admin recibe `403` |
| `/casos`, `/casos/{id}` | POST, GET, PATCH | `usuario_salud` | `caso.usuario_id = usuario.id` (`404` si es de otro usuario; Admin `403/404`) |
| `/casos/{id}/sugerencias` | POST | `usuario_salud` | Dueño del caso; ranking determinista + exclusión PII tutor ante IA |
| `/casos/{id}/chat` | POST | `usuario_salud` | Dueño del caso; filtro anti-prompt-injection y exclusión PII tutor |
| `/dosis/calcular` | POST | `usuario_salud` | Validar rango `0.1 <= peso_kg <= 15.0` en `Decimal` |
| `/medicamentos` | GET | `usuario_salud`, `administrador` | Catálogo activo SAG y condiciones de venta (solo lectura) |
| `/admin/usuarios` | GET, PATCH | `administrador` | MVP opera con las 2 cuentas seed; permite activar/desactivar sin borrado físico |
| `/admin/usuarios/{id}/desbloquear` | POST | `administrador` | Desbloquea cuenta tras 5 fallos, reinicia intentos y audita |
| `/admin/usuarios/{id}/restablecer-clave` | POST | `administrador` | Genera clave temporal aleatoria (`Argon2id`, vence 24 h, `debe_cambiar_clave = true`) mostrada 1 sola vez en `P08` (sin SMTP) |
| `/admin/cargas/sag-csv` | POST | `administrador` | Valida tamaño `<= 5 MB`, UTF-8, columnas y `SEC-010` (`=`, `+`, `-`, `@`, `\t`, `\r`) |
| `/admin/cargas` | GET | `administrador` | Historial de cargas CSV y base de conocimiento |
| `/admin/fichas` | POST, GET, PATCH | `administrador` | Redacta/versiona; publicar requiere `revisor_id != redactor_id` en BD |
| `/fichas/{id}/validar` | POST | `usuario_salud` | Valida clínicamente ficha `en_revision` cuando `usuario.id != redactor_id` |
| `/admin/auditoria` | GET | `administrador` | Solo lectura sobre tabla inmutable `auditoria` |

Respuestas estándar: `401` sin sesión válida, `403` rol insuficiente o cambio de clave temporal pendiente, `404` ante recursos clínicos pertenecientes a otro usuario de salud para evitar enumeración (IDOR).

### 4.3 Amenazas comunes y mitigación (`OWASP Top 10:2021` + `OWASP LLM Top 10:2025`)

| Amenaza | Estándar OWASP | Mitigación en VetAssist |
|---|---|---|
| Acceso a casos/tutores de otro usuario o a rutas admin | `A01:2021` Broken Access Control | RBAC centralizado en FastAPI, comprobación `usuario_id == actual.id` (`404`), bloqueo total del admin ante datos clínicos (`403`), cookies `SameSite=Strict` + anti-CSRF |
| Exposición de credenciales o datos personales del tutor en reposo/tránsito | `A02:2021` Cryptographic Failures | `Caddy 2 (TLS 1.3)` obligatorio, hash `Argon2id` con sal (`argon2-cffi`), cifrado simétrico AES-256 con `pgcrypto` sobre `pacientes.tutor_contacto_cifrado`, respaldos cifrados y llaves fuera de Git |
| Inyección SQL, XSS y CSV Formula Injection | `A03:2021` Injection | Consultas parametrizadas SQLAlchemy, validación Pydantic, escape automático en React (prohibido `dangerouslySetInnerHTML`), y rechazo `SEC-010` ante `=`, `+`, `-`, `@`, `\t`, `\r` en CSV SAG |
| IA que calcula dosis, inventa diagnósticos o decide | `A04:2021` Insecure Design | Ranking (`MotorReglas`) y cálculo (`CalculadoraDosis`, `Decimal`) 100 % deterministas en Python; IA aislada solo para extracción confirmada, explicaciones y chat |
| Puerto PostgreSQL expuesto, debug activo o CORS abierto | `A05:2021` Security Misconfiguration | Red interna Docker Compose exponiendo únicamente `:443` en `Caddy 2`, cabeceras HSTS/CSP/`nosniff`, imágenes base mínimas |
| Dependencias Python o Node con vulnerabilidades conocidas | `A06:2021` Vulnerable and Outdated Components | Versiones fijadas sin librerías obsoletas (prohibido `passlib` y `python-jose`; se usan `argon2-cffi` y `PyJWT`), auditoría con `pip-audit` y `npm audit` |
| Fuerza bruta, credenciales débiles o sesiones persistentes tras logout | `A07:2021` Identification and Authentication Failures | Mínimo 12 caracteres, cuentas precargadas por seed con `Argon2id`, clave temporal en pantalla (vence `24 h`) con cambio forzado en `P02`, `token_version` para revocación, bloqueo 5x y rate limit en `/auth/login` |
| Publicación de fichas sin revisión o alteración del catálogo SAG | `A08:2021` Software and Data Integrity Failures | `CHECK (revisor_id <> redactor_id)` e índice único parcial en PostgreSQL, `hash_sha256` en cargas CSV (`cargas_datos`) |
| Falta de trazabilidad ante incidentes o bloqueos | `A09:2021` Security Logging and Monitoring Failures | Tabla `auditoria` inmutable (trigger `BEFORE UPDATE OR DELETE OR TRUNCATE` + `REVOKE`), logs estructurados con `request_id` sin credenciales ni datos de contacto |
| Manipulación de peticiones salientes del servidor | `A10:2021` SSRF | El backend nunca acepta URLs del usuario; el adaptador `ProveedorIA` solo se conecta por HTTPS a los hosts fijos de OpenAI y Google Gemini |
| Manipulación de instrucciones en texto libre o chat RAG | `LLM01:2025` Prompt Injection | Separación estricta de `system prompt`, sanitización de entrada y aislamiento de datos no confiables |
| Filtración de datos personales del tutor o credenciales a APIs externas | `LLM02:2025` Sensitive Information Disclosure | Exclusión estructural de `tutor_nombre` y `tutor_contacto_cifrado` de todo DTO hacia IA + filtro regex sobre texto libre (`RNF03`) |
| Ejecución insegura de salidas generadas por el LLM | `LLM05:2025` Improper Output Handling | Validación estricta mediante esquema JSON Pydantic y validación de tipos/escape en React antes de renderizar |
| Uso excesivo de privilegios por el modelo de lenguaje | `LLM06:2025` Excessive Agency | El LLM no posee herramientas (*tool calling*), acceso directo a BD ni capacidad de escritura; solo devuelve texto/JSON validado |
| Envenenamiento o mezcla vectorial en `pgvector` | `LLM08:2025` Vector and Embedding Weaknesses | Consulta restringida a `estado = 'publicada'` y `embedding_modelo = :modelo_activo`, respaldada por revisión cruzada `revisor_id <> redactor_id` |
| Alucinación clínica de diagnósticos, dosis o citas inexistentes | `LLM09:2025` Misinformation | Reglas deterministas para ranking/dosis; negación automática si similitud `< 0.75`; verificación programática en backend de cada `fragmento_id` citado |
| Abuso de cuota o denegación de servicio sobre la API de IA | `LLM10:2025` Unbounded Consumption | Límite máximo de consultas por minuto y sesión, `max_output_tokens` acotado y *timeouts* estrictos |

### 4.4 Estándares de codificación segura

- **Validación y saneamiento:** lista blanca de valores (enums), tipos y rangos con Pydantic en todos los endpoints; texto libre acotado en largo.
- **Consultas SQL:** exclusivamente parametrizadas vía SQLAlchemy 2.x; prohibido concatenar SQL.
- **Autenticación y autorización:** dependencias reutilizables RBAC (`get_current_user`, `require_role`, `verify_case_owner`), revocación mediante `token_version`.
- **Gestión de errores:** mensajes genéricos al cliente con `request_id`; trazas completas solo en logs internos libres de secretos o datos de contacto.
- **Cifrado:** TLS 1.3 en `Caddy 2`, hash `Argon2id` (`argon2-cffi`), cifrado AES-256 con `pgcrypto` sobre `pacientes.tutor_contacto_cifrado`, respaldos cifrados y llaves en entorno.
- **Dosis:** aritmética exacta `decimal.Decimal`, rango estricto `0.1 <= peso_kg <= 15.0`.
- **IA:** toda salida de `Gemini 2.5 Flash` se valida con esquema JSON Pydantic y lista blanca de `fragmento_id`.
- **Python/FastAPI:** PEP 8 (`ruff`), tipado estático (`mypy`), análisis SAST (`bandit`), sin `eval`/`exec`/`pickle`.
- **React/JavaScript:** `eslint` con reglas de seguridad, sin `dangerouslySetInnerHTML`, sin tokens JWT en `localStorage`.
- **Proceso:** revisión de código por *pull request* entre ambos integrantes antes de fusionar a `main`, escaneo de secretos (`gitleaks`) y `.env.example` sin valores reales.

## 5. Acceptance Criteria (`AC-SEG-001` a `AC-SEG-011` en orden)

- **AC-SEG-001:** Given un usuario sin sesión, When llama a cualquier endpoint distinto de `/auth/login`, Then recibe `401`.
- **AC-SEG-002:** Given un `usuario_salud`, When llama a cualquier ruta `/admin/*`, Then recibe `403`.
- **AC-SEG-003:** Given un caso clínico de otro usuario, When un `usuario_salud` lo consulta, Then recibe `404`.
- **AC-SEG-004:** Given 5 intentos fallidos en la cuenta demo `usuario_salud`, When intenta un sexto ingreso, Then queda bloqueada hasta que el administrador la desbloquee desde `/admin/usuarios/{id}/desbloquear`.
- **AC-SEG-005:** Given una entrada con `' OR 1=1 --` o `<script>alert(1)</script>`, When se envía, Then no altera la consulta SQL ni se ejecuta en React.
- **AC-SEG-006:** Given una cuenta con clave temporal asignada por el administrador (`debe_cambiar_clave = true`), When inicia sesión, Then el backend restringe toda ruta excepto `/auth/cambiar-clave` (`403`) hasta definir su nueva contraseña.
- **AC-SEG-007:** Given un paciente con `tutor_nombre` y `tutor_contacto_cifrado` y texto libre con un teléfono, When se invoca `ProveedorIA`, Then ningún campo del tutor sale del backend y el teléfono en texto libre se suprime por regex (`RNF03`, `LLM02:2025`).
- **AC-SEG-008:** Given un error interno inesperado, When responde FastAPI, Then entrega `500` genérico con `request_id` sin stack trace ni secretos.
- **AC-SEG-009:** Given un administrador autenticado, When sube un CSV del SAG con extensión/tamaño inválido o fórmulas `=CMD`, `+`, `-`, `@`, `\t`, `\r`, Then `SEC-010` rechaza y registra el error en `cargas_datos`.
- **AC-SEG-010:** Given el administrador autenticado, When intenta acceder a `/pacientes` o `/casos`, Then recibe `403/404` sin ver ningún dato clínico ni del tutor.
- **AC-SEG-011:** Given un usuario con perfil `veterinario` y otro con perfil `enfermero` en el entorno de pruebas, When invocan endpoints clínicos, Then reciben idénticos permisos y su perfil queda trazado en `auditoria`.

## 6. Test Automation Strategy

Pruebas unitarias y de integración (`pytest`), análisis estático (`bandit`, `ruff`, `mypy`, `pip-audit`, `npm audit`) continuo en Sprints 3–4 y escaneo dinámico `OWASP ZAP (baseline)` + prueba integral `PS-01` (10 pasos) en el **Sprint 4 (`03–16 dic`, `SCRUM-17`)**. Ver `spec-process-vetassist-plan-pruebas.md`.

## 7. Rationale & Context

- **Menor privilegio:** el administrador opera infraestructura y catálogos sin acceder nunca a pacientes, tutores ni casos clínicos (`403/404`).
- **Sin autorregistro ni SMTP en MVP:** las 2 cuentas precargadas (`1 admin` + `1 cuenta demo`) reducen drásticamente la superficie de ataque en el prototipo académico.
- **Protección del tutor (Ley N° 19.628 / Ley N° 21.719):** almacenar `tutor_nombre` (protegido por RBAC/TLS) y `tutor_contacto_cifrado` (`pgcrypto` AES-256) excluidos de cualquier prompt enviado a IA concilia la atención en terreno con la privacidad exigida por la ley chilena.

## 8. Dependencies & External Integrations

Librerías modernas activas: `argon2-cffi`, `PyJWT`, `slowapi`, `pydantic`, `sqlalchemy` (prohibido usar `passlib` o `python-jose`); extensión PostgreSQL `pgcrypto`; proxy `Caddy 2 (TLS 1.3)`; APIs externas confirmadas (`OpenAI text-embedding-3-small` y `Google Gemini 2.5 Flash`); `OWASP ZAP`. **Sin servidor SMTP en el MVP.**

## 9. Examples & Edge Cases

- Administrador que intenta publicar su propia ficha sin revisor: PostgreSQL y FastAPI lo rechazan (`revisor_id <> redactor_id`).
- Clave temporal expirada (`24 h`): el administrador genera una nueva clave temporal desde `/admin/usuarios/{id}/restablecer-clave` (sin SMTP) y la entrega por canal interno seguro.
- Enfermero que calcula una dosis en terreno: permitido, con permisos idénticos al veterinario y perfil registrado en auditoría.
- Único administrador intentando desactivar su propia cuenta: el backend rechaza la autodestrucción (`HTTP 400`).
- Único administrador bloqueado por 5 fallos: se libera automáticamente a los 15 minutos o mediante comando CLI administrativo dentro del contenedor Docker (sin depender de SMTP).
- Prompt injection en el chat RAG (`LLM01:2025`): rechazado/neutralizado manteniendo respuesta exclusiva sobre fragmentos publicados o aviso de falta de respaldo.

## 10. Validation Criteria

- Todo endpoint del sistema figura en la matriz de autorización §4.2.
- Cada riesgo de OWASP Top 10 (2021) y OWASP LLM Top 10 (2025) posee mitigación y caso de prueba asociado.
- Cero referencias a librerías inseguras/abandonadas (`passlib`, `python-jose`), códigos LLM desfasados (`LLM06` para fuga de datos) ni servidor SMTP en flujos del MVP.

## 11. Related Specifications

- `spec-architecture-vetassist.md`
- `spec-data-vetassist-modelo.md`
- `spec-process-vetassist-plan-pruebas.md`
