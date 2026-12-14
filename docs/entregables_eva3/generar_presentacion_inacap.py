"""Generador de presentación PowerPoint (.pptx) con formato institucional INACAP
lista para importar en Canva (10 láminas: 10 min exposición + 5 min demo en vivo).

Uso:
    python docs/entregables_eva3/generar_presentacion_inacap.py
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / "3_entrega_eva3" / "VetAssist_Presentacion_INACAP_Canva.pptx"
CAPTURAS = ROOT / "docs" / "entregables_eva3" / "capturas"
BANNER = ROOT / "docs" / "entregables_eva3" / "caratula_eva2_banner.png"
LOGO_INACAP = ROOT / "docs" / "entregables_eva3" / "logo_inacap.png"

# Paleta institucional INACAP + VetAssist sobrio
INACAP_RED = RGBColor(0xC8, 0x10, 0x2E)
DARK_SLATE = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x4B, 0x55, 0x63)
TEAL = RGBColor(0x0F, 0x76, 0x6E)
CARD_BG = RGBColor(0xF3, 0xF4, 0xF6)
BORDER = RGBColor(0xD1, 0xD5, 0xDB)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
WARN_BG = RGBColor(0xFF, 0xF8, 0xE6)
WARN_INK = RGBColor(0x78, 0x35, 0x0F)
WARN_LINE = RGBColor(0xD9, 0x77, 0x06)

FONT = "Arial"


def add_header_footer(slide, kicker: str, title: str, speaker_badge: str, num: int, total: int = 10) -> None:
    # Barra superior roja INACAP
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.12))
    bar.fill.solid()
    bar.fill.fore_color.rgb = INACAP_RED
    bar.line.fill.background()

    # Logo INACAP en la esquina superior izquierda
    if LOGO_INACAP.exists():
        slide.shapes.add_picture(str(LOGO_INACAP), Inches(0.6), Inches(0.25), width=Inches(1.55))

    # Kicker y Título a la derecha del logo (el expositor/tiempo va solo en el diálogo/notas)
    tb_k = slide.shapes.add_textbox(Inches(2.35), Inches(0.25), Inches(10.38), Inches(0.28))
    tf_k = tb_k.text_frame
    tf_k.word_wrap = True
    tf_k.margin_left = tf_k.margin_top = 0
    p_k = tf_k.paragraphs[0]
    r_k = p_k.add_run()
    r_k.text = kicker.upper()
    r_k.font.name = FONT
    r_k.font.size = Pt(10.5)
    r_k.font.bold = True
    r_k.font.color.rgb = INACAP_RED

    tb_t = slide.shapes.add_textbox(Inches(2.35), Inches(0.52), Inches(10.38), Inches(0.62))
    tf_t = tb_t.text_frame
    tf_t.word_wrap = True
    tf_t.margin_left = tf_t.margin_top = 0
    p_t = tf_t.paragraphs[0]
    r_t = p_t.add_run()
    r_t.text = title
    r_t.font.name = FONT
    r_t.font.size = Pt(23.5)
    r_t.font.bold = True
    r_t.font.color.rgb = DARK_SLATE

    # Línea divisoria sutil
    sep = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(1.2), Inches(12.133), Inches(0.02))
    sep.fill.solid()
    sep.fill.fore_color.rgb = BORDER
    sep.line.fill.background()

    # Pie institucional
    tb_f = slide.shapes.add_textbox(Inches(0.6), Inches(7.05), Inches(9.5), Inches(0.3))
    p_f = tb_f.text_frame.paragraphs[0]
    r_f = p_f.add_run()
    r_f.text = "INACAP · Proyecto Integrado (TIHV43) · Grupo Ortega-Cárcamo, Sección C1"
    r_f.font.name = FONT
    r_f.font.size = Pt(9.5)
    r_f.font.color.rgb = MUTED

    tb_n = slide.shapes.add_textbox(Inches(10.8), Inches(7.05), Inches(1.93), Inches(0.3))
    p_n = tb_n.text_frame.paragraphs[0]
    p_n.alignment = PP_ALIGN.RIGHT
    r_n = p_n.add_run()
    r_n.text = f"Diapositiva {num} de {total}"
    r_n.font.name = FONT
    r_n.font.size = Pt(9.5)
    r_n.font.bold = True
    r_n.font.color.rgb = INACAP_RED


def add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    title: str,
    bullets: list[str],
    accent_color: RGBColor | None = None,
) -> None:
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = CARD_BG
    box.line.color.rgb = BORDER

    if accent_color is not None:
        strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(0.08), Inches(height))
        strip.fill.solid()
        strip.fill.fore_color.rgb = accent_color
        strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.22), Inches(top + 0.16), Inches(width - 0.38), Inches(height - 0.28))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

    p0 = tf.paragraphs[0]
    p0.space_after = Pt(8)
    r0 = p0.add_run()
    r0.text = title
    r0.font.name = FONT
    r0.font.size = Pt(15)
    r0.font.bold = True
    r0.font.color.rgb = DARK_SLATE

    for b in bullets:
        p = tf.add_paragraph()
        p.space_after = Pt(6)
        r = p.add_run()
        r.text = f"•  {b}"
        r.font.name = FONT
        r.font.size = Pt(13)
        r.font.color.rgb = DARK_SLATE


def add_stat(slide, left: float, top: float, width: float, num_txt: str, lbl_txt: str, bg: RGBColor) -> None:
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(1.22))
    card.fill.solid()
    card.fill.fore_color.rgb = bg
    card.line.fill.background()
    tf = card.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE

    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    p1.space_after = Pt(4)
    r1 = p1.add_run()
    r1.text = num_txt
    r1.font.name = FONT
    r1.font.size = Pt(24)
    r1.font.bold = True
    r1.font.color.rgb = WHITE

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run()
    r2.text = lbl_txt
    r2.font.name = FONT
    r2.font.size = Pt(11)
    r2.font.color.rgb = WHITE


def set_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text


def build_pptx() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # --- SLIDE 1: PORTADA INSTITUCIONAL INACAP ---
    s1 = prs.slides.add_slide(blank)
    top_bar = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.18))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = INACAP_RED
    top_bar.line.fill.background()

    if LOGO_INACAP.exists():
        s1.shapes.add_picture(str(LOGO_INACAP), Inches(0.6), Inches(0.32), width=Inches(1.9))

    tb_meta_top = s1.shapes.add_textbox(Inches(2.8), Inches(0.42), Inches(9.93), Inches(0.6))
    p_mt = tb_meta_top.text_frame.paragraphs[0]
    p_mt.alignment = PP_ALIGN.RIGHT
    r_mt = p_mt.add_run()
    r_mt.text = "ÁREA TECNOLOGÍAS DE INFORMACIÓN Y CIBERSEGURIDAD\nPROYECTO INTEGRADO (TIHV43) · GRUPO ORTEGA-CÁRCAMO · SECCIÓN C1"
    r_mt.font.name = FONT
    r_mt.font.size = Pt(11)
    r_mt.font.bold = True
    r_mt.font.color.rgb = INACAP_RED

    tb_h1 = s1.shapes.add_textbox(Inches(0.6), Inches(2.15), Inches(6.6), Inches(2.3))
    tf_h1 = tb_h1.text_frame
    tf_h1.word_wrap = True
    p_h1 = tf_h1.paragraphs[0]
    p_h1.space_after = Pt(10)
    r_h1 = p_h1.add_run()
    r_h1.text = "VetAssist"
    r_h1.font.name = FONT
    r_h1.font.size = Pt(40)
    r_h1.font.bold = True
    r_h1.font.color.rgb = DARK_SLATE

    p_sub = tf_h1.add_paragraph()
    p_sub.space_after = Pt(12)
    r_sub = p_sub.add_run()
    r_sub.text = "Tu asistente clínico para emergencias y consultas felinas"
    r_sub.font.name = FONT
    r_sub.font.size = Pt(20)
    r_sub.font.bold = True
    r_sub.font.color.rgb = TEAL

    p_desc = tf_h1.add_paragraph()
    r_desc = p_desc.add_run()
    r_desc.text = (
        "Aplicación web para clínicas pequeñas y atención a domicilio: triage guiado, "
        "apoyo diagnóstico, cálculo exacto de dosis y normativa SAG Chile."
    )
    r_desc.font.name = FONT
    r_desc.font.size = Pt(13.5)
    r_desc.font.color.rgb = MUTED

    # Deslinde clínico
    warn = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(4.75), Inches(6.5), Inches(1.1))
    warn.fill.solid()
    warn.fill.fore_color.rgb = WARN_BG
    warn.line.color.rgb = WARN_LINE
    tf_w = warn.text_frame
    tf_w.word_wrap = True
    tf_w.vertical_anchor = MSO_ANCHOR.MIDDLE
    pw = tf_w.paragraphs[0]
    rw = pw.add_run()
    rw.text = (
        "Compromiso de uso responsable: Prototipo académico de apoyo exclusivo para gatos (0.1–15.0 kg). "
        "No reemplaza al médico veterinario ni receta por sí solo."
    )
    rw.font.name = FONT
    rw.font.size = Pt(11.5)
    rw.font.bold = True
    rw.font.color.rgb = WARN_INK

    # Captura real
    img1 = CAPTURAS / "11_p07_dosis_rag_desktop.png"
    if img1.exists():
        s1.shapes.add_picture(str(img1), Inches(7.35), Inches(1.65), width=Inches(5.4))

    tb_aut = s1.shapes.add_textbox(Inches(0.6), Inches(6.35), Inches(12.1), Inches(0.8))
    tf_a = tb_aut.text_frame
    tf_a.word_wrap = True
    pa = tf_a.paragraphs[0]
    ra = pa.add_run()
    ra.text = "Integrantes: Sebastián Ortega Auriol · Francisco Cárcamo   |   Docente: Manuel Esteban Rojas Villarroel   |   17 de diciembre de 2026"
    ra.font.name = FONT
    ra.font.size = Pt(11.5)
    ra.font.bold = True
    ra.font.color.rgb = DARK_SLATE
    set_notes(s1, "[0:00-1:00 | Francisco] Saludar al cliente/comisión, explicar VetAssist en una frase y aclarar el deslinde clínico desde el segundo 1.")

    # --- SLIDE 2: PROBLEMA ---
    s2 = prs.slides.add_slide(blank)
    add_header_footer(s2, "El Problema en la Clínica Diaria", "Cuando cada minuto cuenta y el apoyo no está a mano", "0:45 – 2:00 · Francisco", 2)
    add_stat(s2, 0.6, 1.45, 2.85, "< 2 min", "Meta esperada en urgencia", INACAP_RED)
    add_stat(s2, 3.68, 1.45, 2.85, "< 5 min", "Meta esperada en consulta", TEAL)
    add_stat(s2, 6.76, 1.45, 2.85, "4.3 / 5", "Valoración de guía paso a paso", DARK_SLATE)
    add_stat(s2, 9.84, 1.45, 2.89, "0 %", "Margen para inventar dosis", INACAP_RED)

    add_card(
        s2, 0.6, 2.95, 5.95, 3.7,
        "¿Qué pasa hoy en turnos y terreno?",
        [
            "Veterinarios recién egresados y técnicos enfrentan urgencias graves (obstrucción urinaria, falla renal) bajo alta presión.",
            "Los programas actuales solo ven agenda y boletas; los manuales están en inglés y sin condición de venta SAG Chile.",
            "Usar un chat de IA genérico es riesgoso: puede inventar dosis y expone datos personales de los dueños.",
        ],
        accent_color=INACAP_RED,
    )
    add_card(
        s2, 6.78, 2.95, 5.95, 3.7,
        "¿Qué resolvimos con VetAssist?",
        [
            "Dos ritmos claros: flujo rápido para Emergencias y flujo completo para Consultas.",
            "Todo en español y con respaldo bibliográfico del Manual clínico del perro y el gato (Muñoz Rascón et al., 2015).",
            "Pensado para el celular: usable con una mano en visitas a domicilio o boxes pequeños.",
        ],
        accent_color=TEAL,
    )
    set_notes(s2, "[1:00-2:15 | Sebastián] Contar el dolor real en turnos nocturnos felinos y citar la encuesta exploratoria (n=11) sin tecnicismos.")

    # --- SLIDE 3: LA SOLUCIÓN ---
    s3 = prs.slides.add_slide(blank)
    add_header_footer(s3, "La Solución", "¿Qué puede hacer tu equipo clínico con VetAssist hoy?", "2:00 – 3:15 · Francisco", 3)
    add_card(
        s3, 0.6, 1.5, 6.0, 5.1,
        "Herramientas listas para Veterinarios y Técnicos",
        [
            "Clasificación de urgencia: preguntas rápidas de triage al iniciar la atención.",
            "Apoyo al diagnóstico: 25 enfermedades felinas reales ordenadas según síntomas, con página exacta del manual.",
            "Calculadora de dosis segura: 30 fármacos felinos calculados en mg y mL para pesos entre 0.1 y 15.0 kg.",
            "Catálogo oficial SAG: buscador con 228 medicamentos felinos autorizados en Chile y alerta de receta.",
        ],
        accent_color=TEAL,
    )
    img3 = CAPTURAS / "12_p07_dosis_rag_tablet_768.png"
    if img3.exists():
        s3.shapes.add_picture(str(img3), Inches(6.95), Inches(1.55), width=Inches(5.75))
    set_notes(s3, "[2:15-3:25 | Francisco] Mostrar los volúmenes reales cargados: 25 enfermedades felinas, 30 fármacos posológicos y 228 productos oficiales del SAG.")

    # --- SLIDE 4: FLUJO EN 4 PASOS ---
    s4 = prs.slides.add_slide(blank)
    add_header_footer(s4, "Experiencia de Uso", "Así se usa en una atención real: 4 pasos simples", "3:15 – 4:45 · Francisco", 4)
    steps = [
        ("1. Evaluar urgencia", "Al abrir un caso, la app pregunta por consciencia, respiración y signos críticos para activar Emergencia o Consulta."),
        ("2. Registrar síntomas", "Marcas signos en pantalla o escribes lo que ves: el sistema sugiere síntomas y tú confirmas cuáles son reales."),
        ("3. Ver sugerencias", "En menos de un segundo ves las posibles enfermedades ordenadas con alertas de urgencia y página del libro."),
        ("4. Calcular y verificar", "Calculas la dosis exacta en mg y mL, revisas si requiere receta SAG y resuelves dudas con el manual."),
    ]
    for i, (st_t, st_b) in enumerate(steps):
        x = 0.6 + i * 3.1
        add_card(s4, x, 1.55, 2.88, 3.85, st_t, [st_b], accent_color=INACAP_RED if i % 2 == 0 else TEAL)

    ctrl = s4.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(5.65), Inches(12.13), Inches(0.95))
    ctrl.fill.solid()
    ctrl.fill.fore_color.rgb = WARN_BG
    ctrl.line.color.rgb = WARN_LINE
    p_c = ctrl.text_frame.paragraphs[0]
    p_c.alignment = PP_ALIGN.CENTER
    r_c = p_c.add_run()
    r_c.text = "Control humano en todo momento: ningún síntoma queda guardado ni ninguna dosis se sugiere sin confirmación del profesional."
    r_c.font.name = FONT
    r_c.font.size = Pt(13.5)
    r_c.font.bold = True
    r_c.font.color.rgb = WARN_INK
    set_notes(s4, "[3:25-4:35 | Sebastián] Explicar el recorrido en 4 pasos como si se lo enseñaras a un veterinario que la usará mañana por primera vez.")

    # --- SLIDE 5: CONFIABILIDAD ---
    s5 = prs.slides.add_slide(blank)
    add_header_footer(s5, "Confiabilidad Clínica", "¿Por qué no inventa dosis ni respuestas?", "4:45 – 6:15 · Sebastián", 5)
    add_card(
        s5, 0.6, 1.55, 5.95, 3.85,
        "1. Cálculos y sugerencias 100 % exactos (sin IA)",
        [
            "Las dosis las calcula la matemática exacta, no una IA: para 4.5 kg siempre entregará el mismo rango sin redondeos peligrosos.",
            "El orden de enfermedades compara tus síntomas confirmados contra reglas fijas del libro.",
            "Resultado: cero improvisación en decisiones críticas.",
        ],
        accent_color=INACAP_RED,
    )
    add_card(
        s5, 6.78, 1.55, 5.95, 3.85,
        "2. Asistente de lectura que solo cita el manual",
        [
            "El chat busca únicamente dentro de las fichas médicas validadas, nunca en todo internet.",
            "Si preguntas algo sin respaldo en el libro, responde honestamente que no tiene información respaldada.",
            "Cada respuesta muestra la página y ficha exacta de donde salió.",
        ],
        accent_color=TEAL,
    )
    add_card(
        s5, 0.6, 5.65, 12.13, 1.0,
        "Idea clave para tu clínica",
        ["La tecnología acelera la lectura y ordena los datos, pero las reglas médicas y las dosis son 100 % exactas y verificables."],
    )
    set_notes(s5, "[4:35-5:50 | Francisco] Traducir determinismo y RAG a lenguaje de confianza clínica: matemática exacta para dosis y chat que solo cita el libro.")

    # --- SLIDE 6: PRIVACIDAD Y ORDEN ---
    s6 = prs.slides.add_slide(blank)
    add_header_footer(s6, "Privacidad y Orden en la Clínica", "Cuidamos los datos de tus clientes y el control de tu equipo", "6:15 – 7:10 · Sebastián", 6)
    add_card(
        s6, 0.6, 1.55, 5.95, 4.9,
        "Protección de los tutores (Ley de Datos)",
        [
            "Contactos protegidos: teléfonos y correos de los dueños se almacenan cifrados en la base de datos.",
            "Cero filtración externa: si alguien escribe un RUT, teléfono o correo en las notas clínicas, se oculta antes de consultar al asistente.",
            "Conexión cifrada de extremo a extremo bajo HTTPS.",
        ],
        accent_color=TEAL,
    )
    add_card(
        s6, 6.78, 1.55, 5.95, 4.9,
        "Control interno y trazabilidad",
        [
            "Cada rol en su lugar: el administrador gestiona cuentas, catálogo SAG y fichas, pero no puede ver pacientes ni casos médicos.",
            "Bloqueo automático tras 5 intentos fallidos de contraseña y claves temporales de un día.",
            "Historial inalterable: toda acción crítica queda en una bitácora que nadie puede editar ni borrar.",
        ],
        accent_color=INACAP_RED,
    )
    set_notes(s6, "[5:50-7:00 | Sebastián] Explicar privacidad de tutores y control interno pensando en el dueño de la clínica y la Ley 21.719.")

    # --- SLIDE 7: TECNOLOGÍAS Y POR QUÉ ---
    s7 = prs.slides.add_slide(blank)
    add_header_footer(s7, "Decisiones Tecnológicas", "¿Qué tecnologías usamos y por qué las escogimos?", "7:10 – 8:05 · Sebastián", 7)
    add_card(
        s7, 0.6, 1.5, 5.95, 2.45,
        "Aplicación Web (React + FastAPI)",
        [
            "Muestra pantallas limpias en PC o celular sin instalar programas y procesa las dosis con exactitud matemática en Python.",
        ],
        accent_color=INACAP_RED,
    )
    add_card(
        s7, 6.78, 1.5, 5.95, 2.45,
        "Base de Datos Única (PostgreSQL 16)",
        [
            "Guarda pacientes, fichas, catálogo SAG, contactos cifrados y búsqueda del manual en un solo motor, evitando mantener 3 bases distintas.",
        ],
        accent_color=TEAL,
    )
    add_card(
        s7, 0.6, 4.18, 5.95, 2.45,
        "Asistente de Lectura (Google Gemini)",
        [
            "Ayuda a leer síntomas desde texto libre y responder dudas citando el libro; conectado de forma aislada para poder cambiarlo sin rehacer la app.",
        ],
        accent_color=TEAL,
    )
    add_card(
        s7, 6.78, 4.18, 5.95, 2.45,
        "Nube Gratuita y Portable (Render + Neon)",
        [
            "Disponible 24/7 con HTTPS a costo $0 CLP hoy, y portable a un servidor propio de la clínica con Docker cuando crezca.",
        ],
        accent_color=INACAP_RED,
    )
    set_notes(s7, "[7:00-8:05 | Francisco] Justificar cada tecnología por su beneficio práctico (costo $0, sin instalar nada, base única y portabilidad).")

    # --- SLIDE 8: CALIDAD COMPROBADA ---
    s8 = prs.slides.add_slide(blank)
    add_header_footer(s8, "Calidad Comprobada", "Resultados reales antes de entregar la plataforma", "8:05 – 9:00 · Sebastián", 8)
    add_stat(s8, 0.6, 1.45, 2.85, "< 0.2 s", "Respuesta al sugerir enfermedades", TEAL)
    add_stat(s8, 3.68, 1.45, 2.85, "95 %", "Acierto en preguntas del manual", INACAP_RED)
    add_stat(s8, 6.76, 1.45, 2.85, "100 %", "Rechazo a preguntas fuera del libro", TEAL)
    add_stat(s8, 9.84, 1.45, 2.89, "$0 CLP", "Costo mensual en la nube", DARK_SLATE)

    add_card(
        s8, 0.6, 2.95, 12.13, 3.7,
        "Resumen de verificación sobre la versión final",
        [
            "Cálculo de dosis: 30 de 30 medicamentos felinos verificados sin errores entre 0.1 y 15.0 kg.",
            "Velocidad real: 0.14 s en sugerencias y 3.5 s en consultas al manual, con 0 caídas.",
            "Catálogo oficial SAG: 228 fármacos felinos cargados correctamente desde el registro oficial.",
            "Prueba en celular y PC: recorridos de urgencia (< 2 min) y consulta (< 5 min) completados sin ayuda.",
        ],
        accent_color=TEAL,
    )
    set_notes(s8, "[8:05-9:05 | Sebastián] Presentar las métricas reales obtenidas antes de la entrega en lenguaje claro.")

    # --- SLIDE 9: ORGANIZACIÓN Y PASE A DEMO ---
    s9 = prs.slides.add_slide(blank)
    add_header_footer(s9, "Organización y Alcance", "Cómo llegamos hasta aquí y qué veremos en vivo", "9:00 – 10:00 · Francisco", 9)
    add_card(
        s9, 0.6, 1.55, 5.95, 3.55,
        "Trabajo ordenado en 4 etapas (8 semanas)",
        [
            "Etapa 1: Diagnóstico del problema y encuesta en terreno.",
            "Etapa 2: Diseño de pantallas, base de datos y seguridad.",
            "Etapa 3: Construcción de la app clínica y fichas médicas.",
            "Etapa 4: Calculadora, asistente, nube y pruebas finales.",
        ],
        accent_color=INACAP_RED,
    )
    add_card(
        s9, 6.78, 1.55, 5.95, 3.55,
        "Transparencia sobre el alcance actual",
        [
            "Prototipo académico funcional enfocado solo en gatos.",
            "Para uso comercial futuro requiere validación por médicos veterinarios colegiados.",
            "Arquitectura preparada para crecer a nuevas especies o clínicas.",
        ],
        accent_color=DARK_SLATE,
    )
    cta = s9.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(5.35), Inches(12.13), Inches(1.25))
    cta.fill.solid()
    cta.fill.fore_color.rgb = INACAP_RED
    cta.line.fill.background()
    tf_cta = cta.text_frame
    tf_cta.vertical_anchor = MSO_ANCHOR.MIDDLE
    p_cta = tf_cta.paragraphs[0]
    p_cta.alignment = PP_ALIGN.CENTER
    r_cta = p_cta.add_run()
    r_cta.text = "▶ Ahora pasemos a verlo funcionando en vivo (5 minutos)\nEmergencia felina completa + Vista privada de administración"
    r_cta.font.name = FONT
    r_cta.font.size = Pt(16)
    r_cta.font.bold = True
    r_cta.font.color.rgb = WHITE
    set_notes(s9, "[9:05-10:00 | Francisco] Cerrar la parte de presentación y dar el pase a la demostración en vivo de 5 minutos.")

    # --- SLIDE 10: GUION DEMO EN VIVO ---
    s10 = prs.slides.add_slide(blank)
    add_header_footer(s10, "Demostración en Vivo · 5 Minutos Finales", "Recorrido en tiempo real: vetassist-6mrx.onrender.com", "10:00 – 15:00 · Ambos", 10)
    add_card(
        s10, 0.6, 1.55, 5.95, 2.4,
        "1. Entrada y vista celular (45 s)",
        ["Ingreso como veterinaria (dra.sofia@vetassist.cl), cinta clínica y adaptación móvil."],
        accent_color=TEAL,
    )
    add_card(
        s10, 6.78, 1.55, 5.95, 2.4,
        "2. Emergencia felina y sugerencias (1.5 min)",
        ["Triage rápido, caso de gato con dolor al orinar (4.5 kg), chips de síntomas y ranking con cita del manual."],
        accent_color=INACAP_RED,
    )
    add_card(
        s10, 0.6, 4.18, 5.95, 2.4,
        "3. Dosis, catálogo SAG y asistente (1.5 min)",
        ["Cálculo exacto en mg y mL, búsqueda en registro SAG Chile y 1 consulta válida + 1 fuera del libro."],
        accent_color=INACAP_RED,
    )
    add_card(
        s10, 6.78, 4.18, 5.95, 2.4,
        "4. Vista de administrador y control (1.25 min)",
        ["Ingreso como admin@vetassist.cl para comprobar que no ve pacientes, gestión de cuentas y bitácora inalterable."],
        accent_color=TEAL,
    )
    set_notes(s10, "[10:00-15:00 | Ambos] Mantener esta lámina de respaldo mientras navegan en vivo en la app.")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PATH))
    print(f"PPTX_INACAP_OK: {OUT_PATH}")


if __name__ == "__main__":
    build_pptx()
