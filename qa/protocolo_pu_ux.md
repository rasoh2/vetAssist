# Protocolo de Prueba de Usabilidad Cronometrada (`PU-UX` — Sección 5.1.4 EVA 3)

- **Proyecto:** VetAssist — Apoyo a la Decisión Clínica Veterinaria Felina (Prototipo Académico)
- **Responsables:** Sebastián Ortega Auriol · Francisco Cárcamo (Grupo Ortega-Cárcamo, Sección C1)
- **Objetivo:** Evaluar la usabilidad, claridad clínica y velocidad de uso del MVP integrado (`P01`–`P09`) en **escritorio y teléfono móvil (`<= 412 px`)** con **2 a 3 usuarios simulados** (compañeros/pares), midiendo cumplimiento de las metas levantadas en el diagnóstico (`< 2 min` en emergencia y `< 5 min` en consulta).
- **URL de prueba:** `https://vetassist-6mrx.onrender.com` *(entorno productivo HTTPS; o `http://localhost:5173` en red local)*
- **Cuenta clínica de prueba:** `dra.sofia@vetassist.cl` (o `dr.andres@vetassist.cl`)

---

## 1. Instrucciones al Participante (leer antes de cronometrar)
1. VetAssist es un **prototipo académico de apoyo clínico**, no emite diagnósticos definitivos ni reemplaza al médico veterinario.
2. Completa los **2 escenarios** en voz alta (*think-aloud*) mientras cronometramos el tiempo sin interrumpirte salvo bloqueo total.
3. No hay respuestas malas: cualquier duda o tropiezo nos sirve para iterar y mejorar la interfaz.

---

## 2. Escenarios Cronometrados

### Escenario A — Urgencia Felina (`P01 → P05-A → P06`) · Meta: **< 2:00 min (`120 s`)**
- **Caso entregado al participante:** *"Ingresa con la cuenta clínica, crea un nuevo caso de **Emergencia** (gato `4.5 kg`), pega el texto: `Gato macho con dolor al orinar, sin orinar hace horas y vejiga distendida`, usa la extracción asistida `RF04`, confirma los chips de signos y genera el ranking diagnóstico en `P06`."*
- **Criterio de éxito:** obtiene el ranking priorizado con cita de *Muñoz Rascón et al. (2015)* y rótulo `"Sugerencia Clínica"` en menos de 120 segundos.

### Escenario B — Consulta, Dosis y RAG (`P04 → P07`) · Meta: **< 5:00 min (`300 s`)**
- **Caso entregado al participante:** *"Registra un paciente nuevo en `P04` (o selecciona a Milo), entra a `P07`, calcula la dosis exacta para `4.25 kg` con Amoxicilina + Ácido Clavulánico verificando `mg`, `mL` y condición SAG, y realiza una pregunta en el chat RAG sobre obstrucción uretral felina."*
- **Criterio de éxito:** visualiza `mg`/`mL` + registro SAG y recibe respuesta RAG con cita y página verificable en menos de 300 segundos.

---

## 3. Planilla de Registro Real (completar durante la sesión)

| Participante | Dispositivo (Móvil / PC) | Escenario A (Meta `< 120 s`) | Escenario B (Meta `< 300 s`) | Completó sin ayuda (Sí/No) | Facilidad percibida (1–5) | Observación / Mejora sugerida |
|---|---|---|---|---|---|---|
| `M.O.` *(Mia Ortega, 4° medio)* | Móvil | `01:50` (`110 s`) | `03:00` (`180 s`) | Sí | `5/5` | Fue fácil; sugiere cambiar el color del botón inferior para avanzar/continuar y diferenciarlo de los demás botones. |
| Participante 2 *(iniciales)* | Móvil / PC | `__:__` | `__:__` | Sí / No | `/5` | *(anotar comentario real)* |
| Participante 3 *(iniciales)* | Móvil / PC | `__:__` | `__:__` | Sí / No | `/5` | *(anotar comentario real)* |

---

## 4. Cierre e Iteración del Diseño (para Sección 5.1.4 del Informe EVA 3)
Anotar aquí las **1 a 3 mejoras concretas** aplicadas al código tras revisar los comentarios reales de los participantes (junto al hash del commit en Git):
1. **Diferenciar visualmente el botón inferior de avance (`P05` y `P06`):** Tras la observación real de `M.O.` en móvil (confusión visual entre los chips seleccionados `.btn-brand` y el botón inferior `"Guardar y ver diagnóstico diferencial →"`), se creó la clase `.btn-advance` (`#1d4ed8`, azul clínico de alto contraste WCAG AA) en [tokens.css](file:///c:/Users/sebas/Desktop/VetAssist/frontend/src/styles/tokens.css) y se aplicó en [P05NuevoCaso.jsx](file:///c:/Users/sebas/Desktop/VetAssist/frontend/src/pages/P05NuevoCaso.jsx) y [P06Asistencia.jsx](file:///c:/Users/sebas/Desktop/VetAssist/frontend/src/pages/P06Asistencia.jsx).
2. *(Completar si surge otro hallazgo en el segundo participante).*
