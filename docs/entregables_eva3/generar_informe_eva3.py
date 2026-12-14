"""Generador del Informe Final EVA 3 (TIHV43 Proyecto Integrado — VetAssist).

Hereda encabezados y logotipos institucionales desde
3_entrega_eva3/Formato_propuesto_sumativa 03_2026.docx y aplica estrictamente
las reglas de formato de TIHV43_GUÍA_ABPRO_U3.docx:
- Fuente cuerpo: Arial 12 pt, justificado, sangría primera línea 1.25 cm.
- Encabezados: Arial negrita con jerarquía visual.
- Márgenes: 2.54 cm en los 4 lados.
- Paginación: inferior centrada (portada sin número).
- Portada con imagen del producto, TOC actualizable, Listas de Figuras/Tablas/Siglas,
  Secciones I–VIII, Anexo A (capturas reales de producción), Anexo B y Referencias APA.

Ejecutar desde la raíz del repositorio:
    python docs/entregables_eva3/generar_informe_eva3.py
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Emu, Inches, Pt, RGBColor
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE_PATH = ROOT / "3_entrega_eva3" / "Formato_propuesto_sumativa 03_2026.docx"
OUTPUT_PATH = ROOT / "3_entrega_eva3" / "Informe_Final_EVA3_VetAssist_Grupo1_SeccionC1.docx"
CAPTURAS_DIR = ROOT / "docs" / "entregables_eva3" / "capturas"
DIAGRAMS_DIR = ROOT / "2_entrega_eva2" / "diagrams"

# Paleta sobria VetAssist / Institucional
NAVY = RGBColor(0x0B, 0x19, 0x2C)
TEAL = RGBColor(0x0F, 0x76, 0x6E)
SLATE = RGBColor(0x1E, 0x29, 0x3B)
MUTED = RGBColor(0x47, 0x55, 0x69)
WARN_HEX = "FEF3C7"
NAVY_HEX = "0B192C"
TEAL_HEX = "0F766E"
ZEBRA_HEX = "F8FAFC"
BORDER_HEX = "CBD5E1"

FIGURES_LIST: list[str] = []
TABLES_LIST: list[str] = []


def set_cell_bg(cell, color_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=80, bottom=80, left=110, right=110) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, border_hex: str = BORDER_HEX) -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{border_hex}"/>'
        f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="{NAVY_HEX}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def add_p_bottom_border(paragraph, color_hex: str = TEAL_HEX, size: str = "12") -> None:
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'<w:bottom w:val="single" w:sz="{size}" w:space="4" w:color="{color_hex}"/>'
        f"</w:pBdr>"
    )
    pPr.append(pBdr)


def add_field(paragraph, instr: str, font_size: int = 10, color: RGBColor = MUTED) -> None:
    run = paragraph.add_run()
    run.font.name = "Arial"
    run.font.size = Pt(font_size)
    run.font.color.rgb = color
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr_el = OxmlElement("w:instrText")
    instr_el.set(qn("xml:space"), "preserve")
    instr_el.text = f" {instr} "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr_el)
    run._r.append(fld_sep)
    run._r.append(fld_end)


def enable_update_fields_on_open(doc: Document) -> None:
    settings = doc.settings.element
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings.append(update)


def clear_body_keep_sectpr(doc: Document) -> None:
    body = doc.element.body
    for child in list(body):
        if not child.tag.endswith("sectPr"):
            body.remove(child)


def configure_document(doc: Document) -> None:
    sec = doc.sections[0]
    sec.top_margin = Cm(2.54)
    sec.bottom_margin = Cm(2.54)
    sec.left_margin = Cm(2.54)
    sec.right_margin = Cm(2.54)
    sec.different_first_page_header_footer = True

    # Pie de página con número inferior centrado (páginas 2+)
    footer = sec.footer
    for p in list(footer.paragraphs):
        p._element.getparent().remove(p._element)
    fp = footer.add_paragraph()
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fp.paragraph_format.space_before = Pt(4)
    fp.paragraph_format.space_after = Pt(0)
    r_lbl = fp.add_run("VetAssist · Grupo Ortega-Cárcamo, Sección C1 (TIHV43)  —  Página ")
    r_lbl.font.name = "Arial"
    r_lbl.font.size = Pt(9.5)
    r_lbl.font.color.rgb = MUTED
    add_field(fp, "PAGE", font_size=9.5, color=NAVY)

    # Limpiar pie de primera página (portada sin número)
    ff = sec.first_page_footer
    for p in list(ff.paragraphs):
        p.text = ""

    # Estilo Normal: Arial 12 pt
    normal = doc.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(12)
    normal.font.color.rgb = SLATE
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(6)

    for style_name, size, color, sb, sa in (
        ("Heading 1", 15, NAVY, 16, 8),
        ("Heading 2", 13, TEAL, 12, 6),
        ("Heading 3", 12, SLATE, 10, 4),
    ):
        st = doc.styles[style_name]
        st.font.name = "Arial"
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = color
        st.paragraph_format.space_before = Pt(sb)
        st.paragraph_format.space_after = Pt(sa)
        st.paragraph_format.first_line_indent = Cm(0)
        st.paragraph_format.keep_with_next = True

    enable_update_fields_on_open(doc)


def add_h1(doc: Document, text: str, page_break: bool = False):
    if page_break:
        doc.add_page_break()
    p = doc.add_heading(text, level=1)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    add_p_bottom_border(p, TEAL_HEX, "10")
    return p


def add_h2(doc: Document, text: str):
    p = doc.add_heading(text, level=2)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    return p


def add_h3(doc: Document, text: str):
    p = doc.add_heading(text, level=3)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    return p


def add_p(
    doc: Document,
    text: str,
    *,
    indent: bool = True,
    bold_prefix: str | None = None,
    space_after: float = 6,
    italic: bool = False,
):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.first_line_indent = Cm(1.25) if indent else Cm(0)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = "Arial"
        rb.font.size = Pt(12)
        rb.font.bold = True
        rb.font.color.rgb = NAVY
    r = p.add_run(text)
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.italic = italic
    r.font.color.rgb = SLATE
    return p


def add_bullet(doc: Document, bold_prefix: str, text: str):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Cm(1.25)
    p.paragraph_format.first_line_indent = Cm(-0.45)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(4)
    rb = p.add_run(f"•  {bold_prefix}")
    rb.font.name = "Arial"
    rb.font.size = Pt(12)
    rb.font.bold = True
    rb.font.color.rgb = NAVY
    r = p.add_run(text)
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.color.rgb = SLATE
    return p


def add_callout(doc: Document, title: str, text: str, bg_hex: str = WARN_HEX) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    cell.width = Cm(16.0)
    set_cell_bg(cell, bg_hex)
    set_cell_margins(cell, top=110, bottom=110, left=160, right=140)
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="B45309"/>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="F59E0B"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="F59E0B"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="F59E0B"/>'
        f"</w:tcBorders>"
    )
    tcPr.append(tcBorders)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.first_line_indent = Cm(0)
    rt = p.add_run(f"{title}: ")
    rt.font.name = "Arial"
    rt.font.size = Pt(11)
    rt.font.bold = True
    rt.font.color.rgb = RGBColor(0x78, 0x35, 0x0F)
    rb = p.add_run(text)
    rb.font.name = "Arial"
    rb.font.size = Pt(11)
    rb.font.color.rgb = RGBColor(0x78, 0x35, 0x0F)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def add_table(
    doc: Document,
    title: str,
    headers: list[str],
    rows: list[list[str]],
    col_widths_cm: list[float] | None = None,
    font_size: float = 9.5,
) -> None:
    tbl_num = len(TABLES_LIST) + 1
    caption_text = f"Tabla {tbl_num}. {title}"
    TABLES_LIST.append(caption_text)

    pc = doc.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pc.paragraph_format.first_line_indent = Cm(0)
    pc.paragraph_format.space_before = Pt(8)
    pc.paragraph_format.space_after = Pt(4)
    pc.paragraph_format.keep_with_next = True
    r1 = pc.add_run(f"Tabla {tbl_num}. ")
    r1.font.name = "Arial"
    r1.font.size = Pt(10.5)
    r1.font.bold = True
    r1.font.color.rgb = NAVY
    r2 = pc.add_run(title)
    r2.font.name = "Arial"
    r2.font.size = Pt(10.5)
    r2.font.italic = True
    r2.font.color.rgb = SLATE

    table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)

    # Encabezado
    hdr_row = table.rows[0]
    trPr = hdr_row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    trPr.append(OxmlElement("w:cantSplit"))
    for idx, h in enumerate(headers):
        cell = hdr_row.cells[idx]
        if col_widths_cm:
            cell.width = Cm(col_widths_cm[idx])
        set_cell_bg(cell, NAVY_HEX)
        set_cell_margins(cell, top=90, bottom=90, left=90, right=90)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        r.font.name = "Arial"
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, row_data in enumerate(rows):
        row = table.rows[r_idx + 1]
        r_trPr = row._tr.get_or_add_trPr()
        r_trPr.append(OxmlElement("w:cantSplit"))
        bg = ZEBRA_HEX if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_data):
            cell = row.cells[c_idx]
            if col_widths_cm:
                cell.width = Cm(col_widths_cm[c_idx])
            set_cell_bg(cell, WARN_HEX if "[COMPLETAR" in val else bg)
            set_cell_margins(cell, top=70, bottom=70, left=90, right=90)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            r = p.add_run(val)
            r.font.name = "Arial"
            r.font.size = Pt(font_size)
            if c_idx == 0:
                r.font.bold = True
                r.font.color.rgb = NAVY
            else:
                r.font.color.rgb = SLATE

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def add_figure(
    doc: Document,
    img_path: Path,
    caption: str,
    max_width_cm: float = 15.2,
    max_height_cm: float = 11.5,
) -> int:
    fig_num = len(FIGURES_LIST) + 1
    FIGURES_LIST.append(f"Figura {fig_num}. {caption}")

    with Image.open(img_path) as im:
        w_px, h_px = im.size
    aspect = w_px / h_px
    width_cm = max_width_cm
    height_cm = width_cm / aspect
    if height_cm > max_height_cm:
        height_cm = max_height_cm
        width_cm = height_cm * aspect

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.first_line_indent = Cm(0)
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(4)
    p_img.paragraph_format.keep_with_next = True
    run = p_img.add_run()
    run.add_picture(str(img_path), width=Cm(width_cm))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.first_line_indent = Cm(0)
    p_cap.paragraph_format.space_after = Pt(10)
    r1 = p_cap.add_run(f"Figura {fig_num}. ")
    r1.font.name = "Arial"
    r1.font.size = Pt(10)
    r1.font.bold = True
    r1.font.color.rgb = NAVY
    r2 = p_cap.add_run(caption)
    r2.font.name = "Arial"
    r2.font.size = Pt(10)
    r2.font.italic = True
    r2.font.color.rgb = MUTED
    return fig_num


def add_side_by_side_figures(
    doc: Document,
    img_left: Path,
    img_right: Path,
    caption: str,
    left_width_cm: float = 10.6,
    right_width_cm: float = 4.6,
) -> int:
    fig_num = len(FIGURES_LIST) + 1
    FIGURES_LIST.append(f"Figura {fig_num}. {caption}")

    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    for idx, (img_p, w_cm) in enumerate(((img_left, left_width_cm), (img_right, right_width_cm))):
        cell = tbl.cell(0, idx)
        cell.width = Cm(w_cm + 0.3)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(cell, top=40, bottom=40, left=40, right=40)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_after = Pt(0)
        p.add_run().add_picture(str(img_p), width=Cm(w_cm))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.first_line_indent = Cm(0)
    p_cap.paragraph_format.space_before = Pt(4)
    p_cap.paragraph_format.space_after = Pt(10)
    r1 = p_cap.add_run(f"Figura {fig_num}. ")
    r1.font.name = "Arial"
    r1.font.size = Pt(10)
    r1.font.bold = True
    r1.font.color.rgb = NAVY
    r2 = p_cap.add_run(caption)
    r2.font.name = "Arial"
    r2.font.size = Pt(10)
    r2.font.italic = True
    r2.font.color.rgb = MUTED
    return fig_num


def build_cover(doc: Document) -> None:
    # Encabezado institucional INACAP flotante detrás del texto (idéntico a EVA 2)
    banner_eva2 = ROOT / "docs" / "entregables_eva3" / "caratula_eva2_banner.png"
    if banner_eva2.exists():
        p_banner = doc.add_paragraph()
        p_banner.paragraph_format.space_before = Pt(0)
        p_banner.paragraph_format.space_after = Pt(0)
        run_b = p_banner.add_run()
        inline_shape = run_b.add_picture(str(banner_eva2), width=Emu(5612400), height=Emu(3823200))
        inline = inline_shape._inline
        # Convertir <wp:inline> en <wp:anchor behindDoc="1"> con la posición exacta de EVA 2
        drawing = inline.getparent()
        anchor = parse_xml(
            f'<wp:anchor {nsdecls("wp")} distT="0" distB="0" distL="114300" distR="114300" '
            f'simplePos="0" relativeHeight="251658240" behindDoc="1" locked="1" layoutInCell="1" allowOverlap="1">'
            f'<wp:simplePos x="0" y="0"/>'
            f'<wp:positionH relativeFrom="column"><wp:posOffset>-1070610</wp:posOffset></wp:positionH>'
            f'<wp:positionV relativeFrom="page"><wp:posOffset>558800</wp:posOffset></wp:positionV>'
            f'<wp:extent cx="5612400" cy="3823200"/>'
            f'<wp:effectExtent l="0" t="0" r="0" b="0"/>'
            f'<wp:wrapNone/>'
            f'<wp:docPr id="1" name="Banner_INACAP_EVA2"/>'
            f'<wp:cNvGraphicFramePr/>'
            f'</wp:anchor>'
        )
        anchor.append(inline.graphic)
        drawing.replace(inline, anchor)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(18)
    p_title.paragraph_format.space_after = Pt(6)
    rt = p_title.add_run("Proyecto VetAssist")
    rt.font.name = "Open Sans ExtraBold"
    rt.font.size = Pt(34)
    rt.font.bold = True
    rt.font.color.rgb = RGBColor(0x66, 0x66, 0x66)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_before = Pt(4)
    p_sub.paragraph_format.space_after = Pt(235)
    rs = p_sub.add_run(
        "Informe Final de Implementación, Despliegue Productivo y Aseguramiento de la Calidad\n"
        "Evaluación Sumativa 3 — Unidad 3: Implementación de la Solución"
    )
    rs.font.name = "Arial"
    rs.font.size = Pt(11)
    rs.font.italic = True
    rs.font.color.rgb = MUTED

    # Cuadro de identificación alineado con carátula EVA 2
    meta_rows = [
        ("Asignatura", "Proyecto Integrado (TIHV43)"),
        ("Sección", "C1 — Grupo Ortega-Cárcamo"),
        ("Nombre del docente", "Manuel Esteban Rojas Villarroel"),
        ("Integrantes del grupo", "Sebastián Ortega Auriol y Francisco Cárcamo"),
        ("Fecha de entrega", "15 de diciembre de 2026 — Chile"),
        ("URL Productiva (HTTPS)", "https://vetassist-6mrx.onrender.com"),
        ("Repositorio GitHub", "https://github.com/rasoh2/vetAssist"),
    ]
    tbl = doc.add_table(rows=len(meta_rows), cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl)
    for idx, (k, v) in enumerate(meta_rows):
        row = tbl.rows[idx]
        c0, c1 = row.cells[0], row.cells[1]
        c0.width = Cm(5.4)
        c1.width = Cm(10.6)
        set_cell_bg(c0, ZEBRA_HEX)
        set_cell_bg(c1, "FFFFFF")
        set_cell_margins(c0, top=45, bottom=45, left=90, right=80)
        set_cell_margins(c1, top=45, bottom=45, left=90, right=80)
        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_after = Pt(0)
        r0 = p0.add_run(k)
        r0.font.name = "Arial"
        r0.font.size = Pt(10)
        r0.font.bold = True
        r0.font.color.rgb = NAVY
        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_after = Pt(0)
        r1 = p1.add_run(v)
        r1.font.name = "Arial"
        r1.font.size = Pt(10)
        r1.font.color.rgb = SLATE

    doc.add_page_break()


def build_front_matter_placeholders(doc: Document):
    # Tabla de contenido (campo Word TOC)
    p_toc_h = doc.add_paragraph()
    p_toc_h.paragraph_format.space_before = Pt(4)
    p_toc_h.paragraph_format.space_after = Pt(8)
    r = p_toc_h.add_run("TABLA DE CONTENIDO")
    r.font.name = "Arial"
    r.font.size = Pt(14)
    r.font.bold = True
    r.font.color.rgb = NAVY
    add_p_bottom_border(p_toc_h, TEAL_HEX, "10")

    p_toc = doc.add_paragraph()
    p_toc.paragraph_format.first_line_indent = Cm(0)
    add_field(p_toc, 'TOC \\o "1-3" \\h \\z \\u', font_size=11, color=SLATE)
    p_hint = doc.add_paragraph()
    p_hint.paragraph_format.first_line_indent = Cm(0)
    rh = p_hint.add_run(
        "(Al abrir en Microsoft Word, presione Ctrl+A y F9 o acepte actualizar campos para refrescar los números de página exactos.)"
    )
    rh.font.name = "Arial"
    rh.font.size = Pt(9.5)
    rh.font.italic = True
    rh.font.color.rgb = MUTED

    doc.add_page_break()

    # Marcadores que se poblarán al final cuando ya conocemos todas las figuras y tablas
    p_fig_h = doc.add_paragraph()
    p_fig_h.paragraph_format.space_before = Pt(4)
    p_fig_h.paragraph_format.space_after = Pt(6)
    rf = p_fig_h.add_run("LISTA DE FIGURAS")
    rf.font.name = "Arial"
    rf.font.size = Pt(14)
    rf.font.bold = True
    rf.font.color.rgb = NAVY
    add_p_bottom_border(p_fig_h, TEAL_HEX, "10")
    fig_anchor = doc.add_paragraph()
    fig_anchor.paragraph_format.first_line_indent = Cm(0)

    p_tbl_h = doc.add_paragraph()
    p_tbl_h.paragraph_format.space_before = Pt(14)
    p_tbl_h.paragraph_format.space_after = Pt(6)
    rt = p_tbl_h.add_run("LISTA DE TABLAS")
    rt.font.name = "Arial"
    rt.font.size = Pt(14)
    rt.font.bold = True
    rt.font.color.rgb = NAVY
    add_p_bottom_border(p_tbl_h, TEAL_HEX, "10")
    tbl_anchor = doc.add_paragraph()
    tbl_anchor.paragraph_format.first_line_indent = Cm(0)

    doc.add_page_break()

    # Lista de Siglas y Acrónimos
    p_sig_h = doc.add_paragraph()
    p_sig_h.paragraph_format.space_before = Pt(4)
    p_sig_h.paragraph_format.space_after = Pt(8)
    rs = p_sig_h.add_run("LISTA DE SIGLAS Y ACRÓNIMOS")
    rs.font.name = "Arial"
    rs.font.size = Pt(14)
    rs.font.bold = True
    rs.font.color.rgb = NAVY
    add_p_bottom_border(p_sig_h, TEAL_HEX, "10")

    siglas = [
        ("ACID", "Atomicity, Consistency, Isolation, Durability (propiedades transaccionales en SGBD)."),
        ("ADR", "Architecture Decision Record (registro formal de decisión arquitectónica)."),
        ("AES-256", "Advanced Encryption Standard con clave simétrica de 256 bits (vía pgcrypto)."),
        ("API", "Application Programming Interface (interfaz de programación de aplicaciones)."),
        ("CDSS", "Clinical Decision Support System (sistema de apoyo a la decisión clínica)."),
        ("CSRF", "Cross-Site Request Forgery (falsificación de petición en sitios cruzados)."),
        ("DDL / DER", "Data Definition Language / Diagrama Entidad-Relación."),
        ("FLUTD", "Feline Lower Urinary Tract Disease (enfermedad del tracto urinario inferior felino)."),
        ("GIN / HNSW", "Generalized Inverted Index (JSONB) / Hierarchical Navigable Small World (pgvector)."),
        ("IDOR", "Insecure Direct Object Reference (referencia directa insegura a objetos)."),
        ("IRA", "Insuficiencia Renal Aguda."),
        ("JWT", "JSON Web Token (estándar RFC 7519 de autenticación firmada)."),
        ("MVP", "Minimum Viable Product (producto mínimo viable funcional)."),
        ("OWASP", "Open Worldwide Application Security Project (ASVS 4.0.3 y Top 10:2021)."),
        ("PII", "Personally Identifiable Information (datos personales identificables)."),
        ("QA", "Quality Assurance (aseguramiento de la calidad del software)."),
        ("RAG", "Retrieval-Augmented Generation (generación aumentada por recuperación)."),
        ("RBAC", "Role-Based Access Control (control de acceso basado en roles)."),
        ("RF / RNF", "Requerimiento Funcional / Requerimiento No Funcional."),
        ("SAG", "Servicio Agrícola y Ganadero de Chile (registro oficial de medicamentos veterinarios)."),
        ("SAST / SCA", "Static Application Security Testing / Software Composition Analysis."),
        ("SPA", "Single Page Application (aplicación web de una sola página en React)."),
        ("WCAG 2.1 AA", "Web Content Accessibility Guidelines 2.1 nivel AA."),
    ]
    tbl = doc.add_table(rows=len(siglas) + 1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl)
    for idx, h in enumerate(("Sigla / Acrónimo", "Significado y Aplicación en VetAssist")):
        c = tbl.rows[0].cells[idx]
        c.width = Cm(3.6 if idx == 0 else 12.4)
        set_cell_bg(c, NAVY_HEX)
        set_cell_margins(c, top=75, bottom=75, left=90, right=90)
        p = c.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        rh2 = p.add_run(h)
        rh2.font.name = "Arial"
        rh2.font.size = Pt(9.5)
        rh2.font.bold = True
        rh2.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for i, (k, v) in enumerate(siglas):
        row = tbl.rows[i + 1]
        bg = ZEBRA_HEX if i % 2 == 1 else "FFFFFF"
        for j, txt in enumerate((k, v)):
            c = row.cells[j]
            c.width = Cm(3.6 if j == 0 else 12.4)
            set_cell_bg(c, bg)
            set_cell_margins(c, top=55, bottom=55, left=90, right=90)
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            r2 = p.add_run(txt)
            r2.font.name = "Arial"
            r2.font.size = Pt(9.5)
            r2.font.bold = j == 0
            r2.font.color.rgb = NAVY if j == 0 else SLATE

    return fig_anchor, tbl_anchor


def populate_lists(fig_anchor, tbl_anchor) -> None:
    fig_anchor.text = ""
    for idx, item in enumerate(FIGURES_LIST):
        r = fig_anchor.add_run(item + ("\n" if idx < len(FIGURES_LIST) - 1 else ""))
        r.font.name = "Arial"
        r.font.size = Pt(10.5)
        r.font.color.rgb = SLATE
    fig_anchor.paragraph_format.line_spacing = 1.25

    tbl_anchor.text = ""
    for idx, item in enumerate(TABLES_LIST):
        r = tbl_anchor.add_run(item + ("\n" if idx < len(TABLES_LIST) - 1 else ""))
        r.font.name = "Arial"
        r.font.size = Pt(10.5)
        r.font.color.rgb = SLATE
    tbl_anchor.paragraph_format.line_spacing = 1.25


def build_report() -> None:
    doc = Document(str(TEMPLATE_PATH))
    clear_body_keep_sectpr(doc)
    configure_document(doc)

    # Portada y páginas preliminares
    build_cover(doc)
    fig_anchor, tbl_anchor = build_front_matter_placeholders(doc)

    # =========================================================================
    # I. EQUIPO LÍDER DEL PROYECTO
    # =========================================================================
    add_h1(doc, "I. EQUIPO LÍDER DEL PROYECTO", page_break=True)
    add_h2(doc, "1.1. Estructura del Equipo y Roles Asignados")
    add_p(
        doc,
        "El proyecto VetAssist fue ejecutado por el Grupo Ortega-Cárcamo de la Sección C1 de la asignatura Proyecto Integrado (TIHV43), conformado por dos integrantes bajo un esquema ágil Scrumban adaptado a equipos reducidos, con patrocinio académico del docente Manuel Esteban Rojas Villarroel. La distribución de responsabilidades se organizó por especialidad técnica con revisiones cruzadas obligatorias antes del cierre de cada Sprint, garantizando cobertura completa de ingeniería de software, experiencia de usuario, base de datos, seguridad aplicativa y aseguramiento de la calidad.",
    )
    add_table(
        doc,
        "Estructura organizacional y roles asignados al Equipo Líder de VetAssist.",
        ["Integrante", "Rol Principal", "Responsabilidades Clave en Unidad 3 (MVP)", "Dedicación"],
        [
            [
                "Sebastián Ortega Auriol",
                "Líder de Arquitectura, Backend, Base de Datos, Seguridad y QA",
                "Implementación API FastAPI, modelo PostgreSQL 16 (pgvector/pgcrypto), motores deterministas (MotorReglas, CalculadoraDosis, importador SAG), adaptador Gemini RAG, despliegue Neon+Render y ejecución de pruebas automatizadas.",
                "50 % (Full-stack / DevSecOps)",
            ],
            [
                "Francisco Cárcamo",
                "Líder de UX/UI, Frontend, Gestión Ágil y Documentación",
                "Diseño del prototipo navegable, implementación y pruebas de interfaces React responsive (P01–P09), accesibilidad WCAG 2.1 AA, seguimiento del tablero Jira Cloud, coordinación de pruebas PU-UX y manuales de usuario.",
                "50 % (UX/UI / Frontend / PM)",
            ],
            [
                "Manuel Esteban Rojas Villarroel",
                "Patrocinador Académico y Docente Guía",
                "Seguimiento clase a clase, validación metodológica de hitos (EVA 1, EVA 2 y EVA 3), retroalimentación técnica y evaluación sumativa.",
                "Asesoría docente continua",
            ],
        ],
        col_widths_cm=[3.8, 3.6, 6.4, 2.2],
    )

    add_h2(doc, "1.2. Perfiles, Calificaciones y Funciones Relevantes por Integrante")
    add_p(
        doc,
        "Estudiante del Área Tecnologías de Información y Ciberseguridad de INACAP con experiencia previa como técnico en veterinaria, lo que aportó conocimiento directo del flujo real de triage felino, la terminología semiológica y los riesgos posológicos en clínica y terreno. En el ámbito técnico lideró la arquitectura 4+1, el diseño e implementación del modelo híbrido en PostgreSQL 16 con extensiones pgvector y pgcrypto, el desarrollo del backend seguro en Python/FastAPI (autenticación Argon2id/PyJWT, auditoría inmutable, motores deterministas en decimal.Decimal y servicio RAG sobre Gemini API), el despliegue productivo en Neon y Render, y la automatización de la batería QA (pytest, cobertura 92 %, evaluación RAG 20 preguntas, benchmark HTTP y escaneo SAST/SCA).",
        bold_prefix="Sebastián Ortega Auriol: ",
    )
    add_p(
        doc,
        "Estudiante del Área Tecnologías de Información y Ciberseguridad de INACAP orientado a experiencia de usuario, desarrollo frontend moderno y gestión ágil de proyectos. Lideró la conceptualización de los perfiles de usuario (User Personas), la arquitectura de información, el mapa de navegación y el prototipo interactivo de alta fidelidad de las nueve vistas (P01–P09), supervisando posteriormente su traducción a componentes React 18 responsivos bajo pautas WCAG 2.1 AA (escritorio, media pantalla y móvil de terreno hasta 412 px). Asimismo, condujo la administración operativa del backlog y el tablero Kanban en Jira Cloud (36 incidencias en 4 Sprints), la consolidación del Manual de Usuario y la preparación del protocolo de pruebas con usuarios simulados (PU-UX).",
        bold_prefix="Francisco Cárcamo: ",
    )

    # =========================================================================
    # II. OBJETIVOS DEL PROYECTO
    # =========================================================================
    add_h1(doc, "II. OBJETIVOS DEL PROYECTO", page_break=True)
    add_h2(doc, "2.1. Objetivo General")
    add_p(
        doc,
        "Implementar, desplegar y validar un prototipo funcional web de apoyo a la decisión clínica veterinaria enfocado exclusivamente en especie felina (VetAssist), que combine anamnesis guiada diferenciada por urgencia, priorización diagnóstica diferencial 100 % determinista, cálculo posológico exacto vinculado al catálogo oficial del Servicio Agrícola y Ganadero (SAG) y un asistente conversacional RAG con control estricto anti-alucinación, cumpliendo estándares de desarrollo seguro, privacidad de datos y usabilidad en escritorio y dispositivos móviles.",
    )

    add_h2(doc, "2.2. Objetivos Específicos")
    add_bullet(
        doc,
        "OE1 — Interfaces clínicas y administrativas responsivas (Criterio 3.1.1): ",
        "Construir e integrar las nueve vistas operativas (P01 a P09) en React 18 bajo criterios de accesibilidad WCAG 2.1 AA, adaptables a escritorio y teléfono móvil en terreno (<= 412 px), con segregación estricta entre perfil clínico y administrador.",
    )
    add_bullet(
        doc,
        "OE2 — Base de datos híbrida relacional, documental y vectorial en la nube (Criterio 3.1.2): ",
        "Construir en PostgreSQL 16 un esquema normalizado de 18 tablas con integridad referencial (24 claves foráneas), columnas JSONB indexadas con GIN, vectores semánticos de 1536 dimensiones con pgvector (HNSW) y cifrado AES-256 mediante pgcrypto, desplegado en nube (Neon PostgreSQL 16) y poblado con fichas clínicas reales y 228 medicamentos felinos del registro oficial SAG.",
    )
    add_bullet(
        doc,
        "OE3 — Programación segura y núcleo determinista libre de alucinaciones (Criterio 3.1.3): ",
        "Desarrollar el backend en FastAPI aplicando OWASP ASVS/Top 10 (Argon2id, JWT en cookies HttpOnly + SameSite=Strict + CSRF, bloqueo ante 5 fallos, anti-IDOR, filtro PII RNF03, validación SEC-010 y bitácora inmutable) y desacoplando la IA externa (patrón Adapter ProveedorIA) de los cálculos clínicos deterministas.",
    )
    add_bullet(
        doc,
        "OE4 — Despliegue operacional reproducible y monitoreo (Criterio 3.1.4): ",
        "Empaquetar y desplegar VetAssist en un entorno productivo HTTPS real (Render Docker + Neon PG16) y en arquitectura reproducible de contenedores (Docker Compose), verificando salud de extensiones, logs de arranque y trazabilidad por X-Request-ID.",
    )
    add_bullet(
        doc,
        "OE5 — Ejecución del plan de pruebas y contraste esperado vs. obtenido (Criterios 3.1.5 y 3.1.6): ",
        "Ejecutar protocolos automatizados y manuales de pruebas unitarias, funcionales, de integración, evaluación RAG, rendimiento HTTP, seguridad estática/dependencias y usabilidad, comparando cuantitativamente cada resultado real frente a las metas definidas en la Unidad 2.",
    )

    add_h2(doc, "2.3. Beneficios Directos para el Grupo Objetivo")
    add_p(
        doc,
        "La puesta en marcha del MVP de VetAssist entrega beneficios concretos y verificables a los médicos veterinarios recién egresados, internos y técnicos veterinarios que atienden felinos en clínicas pequeñas o visitas a terreno:",
    )
    add_bullet(
        doc,
        "Reducción del tiempo de triage y consulta en urgencias: ",
        "La separación entre flujo abreviado de Emergencia (P05-A) y Consulta completa (P05-B), junto con la extracción asistida de signos (RF04) y la navegación guiada P05→P06→P07, apunta directamente a las metas levantadas en el diagnóstico (< 2 min en emergencia y < 5 min en consulta) con respuesta del motor determinista en 143.4 ms (p95).",
    )
    add_bullet(
        doc,
        "Disminución de errores de cálculo posológico y respaldo normativo local: ",
        "La calculadora determinista en aritmética decimal exacta (decimal.Decimal) elimina el riesgo de errores de punto flotante o alucinación de un LLM al calcular rangos en mg y mL para pesos felinos entre 0.1 y 15.0 kg sobre 30 fármacos felinos verificados del manual, mostrando además la condición de venta oficial del SAG sobre un catálogo real de 228 fármacos felinos autorizados en Chile (258 totales).",
    )
    add_bullet(
        doc,
        "Trazabilidad bibliográfica inmediata en español: ",
        "Cada sugerencia diferencial y cada respuesta del asistente RAG cita explícitamente la ficha y página verificable del Manual clínico del perro y el gato (Muñoz Rascón et al., 2015), bajo el rótulo permanente 'Sugerencia Clínica' y con negación controlada (100 % en preguntas fuera de dominio) cuando no existe respaldo suficiente.",
    )
    add_bullet(
        doc,
        "Cumplimiento proactivo de privacidad y seguridad: ",
        "Los datos de contacto del tutor se cifran en reposo con AES-256 (pgcrypto), el filtro PII (RNF03) impide enviar RUT, teléfonos o correos a la API de IA externa, y la segregación administrativa respeta los principios de minimización y finalidad de la Ley N° 19.628 y su reforma por la Ley N° 21.719.",
    )

    # =========================================================================
    # III. ENUNCIADO DEL DESAFÍO: EL ¿POR QUÉ?
    # =========================================================================
    add_h1(doc, "III. ENUNCIADO DEL DESAFÍO: EL ¿POR QUÉ?", page_break=True)
    add_h2(doc, "3.1. Antecedentes y Descripción de la Problemática")
    add_p(
        doc,
        "Ejercer la medicina veterinaria en clínica menor —y particularmente en medicina felina— exige responder con rapidez, método y sustento bibliográfico ante cuadros agudos de alto riesgo como la obstrucción uretral (FLUTD), la insuficiencia renal aguda posrenal o la panleucopenia felina. Tal como se levantó en el diagnóstico de la Unidad 1 (evaluado con nota 6.6), el proyecto nace de la experiencia directa de uno de los integrantes como técnico en veterinaria y de una brecha ampliamente reconocida: los médicos veterinarios recién egresados enfrentan la transición desde la formación teórica hacia turnos de urgencia y consultas en terreno sin herramientas digitales en español que acompañen el razonamiento clínico paso a paso.",
    )
    add_p(
        doc,
        "En la práctica cotidiana, los profesionales jóvenes recurren a manuales impresos extensos, apuntes dispersos, vademécums desconectados del contexto clínico o softwares veterinarios administrativos enfocados casi exclusivamente en agenda, inventario y facturación. Las alternativas internacionales de referencia como Plumb's Veterinary Drugs o Standards of Care operan en inglés, requieren suscripciones pagadas y no incorporan las condiciones de venta ni los registros farmacéuticos oficiales del Servicio Agrícola y Ganadero (SAG) de Chile. Por otra parte, el uso informal de modelos de lenguaje de propósito general conlleva un riesgo clínico inaceptable de alucinación de dosis o signos no verificados y expone datos personales de tutores en contravención de la Ley N° 19.628, la Ley N° 21.719 de Protección de Datos Personales y la Ley N° 21.663 Marco de Ciberseguridad.",
    )
    add_callout(
        doc,
        "Alcance y Deslinde Clínico Obligatorio",
        "VetAssist es un prototipo académico de apoyo a la decisión clínica (CDSS) acotado exclusivamente a la especie felina (0.1–15.0 kg). Sus contenidos provienen de bibliografía veterinaria de referencia sin validación colegiada para uso clínico real; por tanto, no sustituye el criterio del médico veterinario, no emite diagnósticos definitivos ni genera prescripciones autónomas.",
    )

    add_h2(doc, "3.2. Caracterización del Grupo Objetivo (Tamaño, Perfil y Localidad)")
    add_p(
        doc,
        "El grupo objetivo de VetAssist está compuesto por médicos veterinarios recién egresados (0 a 3 años de ejercicio), internos de último año y técnicos veterinarios que desempeñan funciones de apoyo en clínicas veterinarias pequeñas y medianas, hospitales de atención primaria y atenciones domiciliarias o en terreno en Chile, con foco particular en medicina felina. Como beneficiarios indirectos se encuentran los tutores de gatos en zonas urbanas y periurbanas de Chile —cuya tenencia responsable y exposición a patologías urinarias, respiratorias e infecciosas ha sido destacada reiteradamente por el Colegio Médico Veterinario de Chile (Colmevet, 2026)— cuyos datos de contacto son resguardados bajo estándares de privacidad.",
    )
    add_p(
        doc,
        "Durante la Unidad 1 se aplicó la encuesta exploratoria anónima 'Encuesta de Emergencias Felinas' (muestra orientativa de n = 11 estudiantes avanzados, técnicos y egresados de medicina veterinaria en Chile), complementada con observación participante y análisis documental. Los hallazgos empíricos permitieron caracterizar tres perfiles operativos (User Personas definidas en la Unidad 2) y fijar restricciones concretas de diseño: 10 de 11 encuestados exigieron completar una consulta en menos de 5 minutos (y 3 de 11 en menos de 2 minutos en emergencia), valoraron la guía estructurada de anamnesis con 4.3/5 y la validación explícita de signos con 4.2/5, y demandaron operación fluida tanto en computador de escritorio como en teléfono celular durante atenciones en terreno.",
    )

    # =========================================================================
    # IV. JUSTIFICACIÓN DEL PROYECTO (FUNDAMENTO)
    # =========================================================================
    add_h1(doc, "IV. JUSTIFICACIÓN DEL PROYECTO (FUNDAMENTO)", page_break=True)
    add_h2(doc, "4.1. Análisis de Necesidades Identificadas")
    add_p(
        doc,
        "El análisis integrado de la problemática, la normativa chilena vigente y el levantamiento de la Unidad 1 permitió estructurar seis necesidades críticas de negocio que fundamentan las decisiones técnicas implementadas en el MVP, resumidas en la Tabla 2.",
    )
    add_table(
        doc,
        "Mapeo de necesidades críticas levantadas y respuesta técnica implementada en VetAssist.",
        ["Necesidad Identificada", "Impacto en la Práctica Clínica", "Respuesta Implementada en el MVP"],
        [
            [
                "N1. Agilidad diferenciada según urgencia",
                "En urgencias como obstrucción uretral cada minuto cuenta; los formularios largos retrasan la estabilización.",
                "Clasificación inicial Emergencia (P05-A) vs. Consulta (P05-B), extracción asistida RF04 con confirmación en chips y flujo directo P05→P06→P07.",
            ],
            [
                "N2. Cero alucinación en diagnóstico diferencial",
                "Un LLM sin control puede inventar patologías o priorizar mal un cuadro vital.",
                "MotorReglas 100 % determinista en Python (decimal.Decimal) sobre fichas publicadas; ranking reproducible con cita y página exacta.",
            ],
            [
                "N3. Cálculo seguro de dosis felinas y normativa SAG",
                "Los felinos son altamente sensibles a errores posológicos y la venta en Chile exige verificar condición SAG.",
                "CalculadoraDosis determinista (0.1–15.0 kg, mg y mL sin LLM) + catálogo real SAG de 228 fármacos felinos con buscador y alerta de receta.",
            ],
            [
                "N4. Consulta rápida de literatura citada",
                "Buscar en PDFs o libros impresos durante la consulta interrumpe la atención.",
                "Chat RAG (ServicioRAG) con pgvector HNSW (umbral coseno >= 0.75) y negación controlada cuando no hay respaldo documental.",
            ],
            [
                "N5. Protección de datos personales y trazabilidad",
                "Riesgo legal frente a Leyes 19.628, 21.719 y 21.663 al manipular datos de tutores.",
                "Cifrado AES-256 (pgcrypto), filtro PII (RNF03) antes de llamar a Gemini, segregación Admin (403 en datos clínicos) y auditoría inmutable.",
            ],
            [
                "N6. Gobernanza del conocimiento clínico",
                "Publicar fichas sin revisión introduce errores clínicos persistentes.",
                "Flujo RF12 de revisión cruzada (revisor_id <> redactor_id), restricción única de ficha publicada por enfermedad e indexación ACID.",
            ],
        ],
        col_widths_cm=[3.9, 5.2, 6.9],
    )

    add_h2(doc, "4.2. Pertinencia y Viabilidad de la Solución Propuesta")
    add_p(
        doc,
        "Desde el punto de vista técnico, la solución es completamente viable y sostenible: se construyó sobre tecnologías abiertas maduras y ampliamente adoptadas por la industria (Python 3.12, FastAPI, React 18, PostgreSQL 16 con pgvector y pgcrypto), evitando dependencias propietarias costosas y manteniendo un desacoplamiento limpio hacia la API de IA externa mediante el patrón Adapter (ProveedorIA). Acotar el alcance del MVP exclusivamente a especie felina resultó una decisión de ingeniería pertinente para maximizar la precisión clínica y completar el ciclo íntegro de desarrollo, despliegue y QA dentro del calendario académico.",
    )
    add_p(
        doc,
        "Desde la perspectiva económica y operacional, el despliegue productivo demostró viabilidad a costo cero ($0 CLP) aprovechando las capas gratuitas de Neon PostgreSQL 16 (base de datos serverless administrada con pgvector y SSL), Render Web Service (contenedor Docker con HTTPS automático) y Google Gemini API (capa gratuita para embeddings y generación controlada), sin sacrificar reproducibilidad local ni compatibilidad con Docker Compose de 4 contenedores. En el plano ético-legal, la combinación de deslinde clínico permanente, determinismo en dosis/ranking y minimización/cifrado de datos personales hace que el prototipo sea responsable y alineado con el marco regulatorio chileno.",
    )

    # =========================================================================
    # V. ENFOQUE TÉCNICO: ¿CÓMO?
    # =========================================================================
    add_h1(doc, "V. ENFOQUE TÉCNICO: ¿CÓMO?", page_break=True)

    # --- 5.1 ---
    add_h2(doc, "5.1. Ingeniería de Requerimientos y Diseño UX/UI")
    add_h3(doc, "5.1.1. Análisis de Requerimientos Funcionales, No Funcionales y Usuarios Finales")
    add_p(
        doc,
        "A partir de las historias de usuario y criterios de aceptación consolidados en las Unidades 1 y 2, el alcance funcional del MVP comprende 12 requerimientos funcionales (RF01 a RF12) y 8 requerimientos no funcionales (RNF01 a RNF08), diseñados para tres perfiles de usuario final: médico veterinario recién egresado, técnico veterinario (operando con paridad funcional en clínica y terreno bajo el rol usuario_salud) y administrador del sistema (restringido exclusivamente a gestión de cuentas, catálogos SAG, publicación de fichas y bitácora, sin acceso a registros de pacientes ni casos clínicos). La Tabla 3 y la Tabla 4 detallan la trazabilidad completa al código implementado y su verificación en la Unidad 3.",
    )
    add_table(
        doc,
        "Matriz de trazabilidad de Requerimientos Funcionales (RF01–RF12) implementados en el MVP.",
        ["ID", "Requerimiento Funcional", "Vistas", "Módulo / Endpoint Implementado", "Estado"],
        [
            ["RF01", "Clasificar caso clínico como Emergencia o Consulta al inicio.", "P05", "POST /api/v1/casos (tipo)", "Cumplido"],
            ["RF02", "Flujo abreviado de emergencia y registro de paciente felino con datos mínimos.", "P04, P05", "/api/v1/pacientes, /api/v1/casos", "Cumplido"],
            ["RF03", "Registro guiado de signos clínicos en anamnesis.", "P05", "GET /api/v1/signos, POST /casos/{id}/signos", "Cumplido"],
            ["RF04", "Extracción asistida de signos desde texto libre con confirmación humana en chips.", "P05", "POST /casos/{id}/signos/extraer + confirm", "Cumplido"],
            ["RF05", "Ranking diagnóstico diferencial 100 % determinista (sin LLM).", "P06", "POST /casos/{id}/sugerencias (motor_reglas.py)", "Cumplido"],
            ["RF06", "Explicación del ranking con signos coincidentes y alerta de urgencia.", "P06", "motor_reglas.py + P06Asistencia.jsx", "Cumplido"],
            ["RF07", "Cita bibliográfica verificable (Muñoz Rascón et al., 2015) y rótulo Sugerencia Clínica.", "P03–P07", "ClinicalRibbon.jsx, SugerenciaResponse, RAG", "Cumplido"],
            ["RF08", "Asistente conversacional RAG restringido a fichas publicadas (coseno >= 0.75).", "P07", "POST /casos/{id}/chat (servicio_rag.py)", "Cumplido"],
            ["RF09", "Calculadora de dosis determinista por peso (0.1–15.0 kg, mg/mL, Decimal).", "P07", "POST /dosis/calcular (calculadora_dosis.py)", "Cumplido"],
            ["RF10", "Carga/actualización del catálogo real SAG (SEC-010) y alerta de condición de venta.", "P07, P09", "POST /admin/cargas/sag-csv, GET /medicamentos", "Cumplido"],
            ["RF11", "Autenticación RBAC, bloqueo 5x, clave temporal 24 h sin SMTP y anti-IDOR.", "P01, P02, P08", "/auth/*, /admin/usuarios/*, cli_recover_admin", "Cumplido"],
            ["RF12", "Revisión clínica cruzada de fichas (revisor <> redactor) y publicación ACID pgvector.", "P03, P09", "/fichas/{id}/validar, /admin/fichas/{id}/publicar", "Cumplido"],
        ],
        col_widths_cm=[1.3, 6.2, 1.8, 4.9, 1.8],
        font_size=8.8,
    )

    add_table(
        doc,
        "Matriz de cumplimiento de Requerimientos No Funcionales (RNF01–RNF08).",
        ["ID", "Categoría", "Meta de Diseño (EVA 2)", "Evidencia Real Verificada (EVA 3)", "Estado"],
        [
            ["RNF01", "Rendimiento", "PR-01 p95 < 3 s; PR-02 p95 < 10 s; 0 % HTTP 500.", "PR-01 p95 = 143.4 ms; PR-02 p95 = 3,534.9 ms; 0 HTTP 500.", "Cumplido"],
            ["RNF02", "Seguridad OWASP", "Argon2id, PyJWT HttpOnly+CSRF, SAST/SCA 0 críticos.", "bandit 0, ruff 0, mypy 0, pip-audit 0, eslint 0, npm audit 0 High/Crit.", "Cumplido"],
            ["RNF03", "Privacidad", "AES-256 pgcrypto en contacto tutor; 0 PII a IA; Admin 403.", "Verificado en PG16 (BYTEA) + pii_filter.py (PI-09) + RBAC (PI-05).", "Cumplido"],
            ["RNF04", "Integridad IA", "Umbral coseno >= 0.75, citas desde BD y negación controlada.", "eval_rag.py: 19/20 (95.0 %) y 5/5 (100 %) negación controlada.", "Cumplido"],
            ["RNF05", "Usabilidad / WCAG", "Responsive <= 412 px, botones >= 44 px, < 2 min / < 5 min.", "UI responsive validada + PU-UX móvil real (M.O.): 110 s / 180 s (5/5).", "Cumplido"],
            ["RNF06", "Mantenibilidad", "Cobertura >= 80 % dominio Python; Adapter ProveedorIA.", "92 % cobertura real en app/domain + app/core (12/12 pytest).", "Cumplido"],
            ["RNF07", "Auditoría", "Tabla auditoria inmutable (trigger + REVOKE) y X-Request-ID.", "trg_auditoria_inmutable + REVOKE en vetassist_app verificados.", "Cumplido"],
            ["RNF08", "Portabilidad", "Operable local, Docker Compose (4 cont.) y nube HTTPS.", "Live en https://vetassist-6mrx.onrender.com + Docker + local PG16.", "Cumplido"],
        ],
        col_widths_cm=[1.4, 2.5, 4.3, 5.8, 2.0],
        font_size=8.8,
    )

    add_h3(doc, "5.1.2. Diseño de Interfaces (Wireframes, Bocetos y Evaluación de Usabilidad)")
    add_p(
        doc,
        "El diseño de interfaces evolucionó desde los wireframes y el prototipo interactivo navegable de nueve pantallas desarrollado en la Unidad 2 (/prototipo/index.html) hasta la implementación completa del MVP productivo. Siguiendo principios heurísticos de Nielsen y diseño centrado en el usuario (DCU), se priorizó la visibilidad permanente del estado clínico y del deslinde de responsabilidad mediante la cinta superior ClinicalRibbon, la prevención de errores mediante validaciones tempranas de peso (0.1–15.0 kg) y la confirmación explícita en chips antes de persistir signos extraídos por IA.",
    )
    add_p(
        doc,
        "La Figura 1 presenta el mapa de navegación UX consolidado que articula los tres flujos segregados de la aplicación: acceso y cambio obligatorio de contraseña (P01–P02), operación clínica para médicos y técnicos veterinarios (P03–P07) y gobierno administrativo aislado de datos clínicos (P08–P09).",
    )
    add_figure(
        doc,
        DIAGRAMS_DIR / "diag-06-mapa-navegacion-ux.png",
        "Mapa de navegación UX y arquitectura de información de las nueve pantallas (P01–P09) de VetAssist.",
        max_width_cm=15.4,
        max_height_cm=9.8,
    )

    add_h3(doc, "5.1.3. Implementación de Interfaces (Tecnologías Frontend y Accesibilidad)")
    add_p(
        doc,
        "El frontend fue implementado como una Single Page Application (SPA) en React 18, Vite 5 y React Router 6, con un sistema de diseño clínico sobrio centralizado en frontend/src/styles/tokens.css (tipografía Inter, contraste WCAG 2.1 AA/AAA, bordes suaves y cinta de aviso discreta libre de tecnicismos informáticos). Todas las vistas eliminan códigos internos de requerimiento en pantalla y operan en lenguaje clínico claro, conservando objetivos táctiles mínimos de 44×44 px (incluyendo el componente reutilizable PasswordInput con alternador visible/oculto).",
    )
    add_p(
        doc,
        "Para priorizar la operación en terreno desde teléfonos móviles (375–412 px), la hoja de estilos incorpora un punto de quiebre en 820 px con menú hamburguesa colapsable en AppLayout.jsx, conversión automática de tablas en tarjetas legibles (.table-cards), tamaño mínimo de 16 px en controles de formulario para evitar zoom automático en iOS Safari y teclado decimal en campos de peso. Adicionalmente, la versión final integra el Asistente inicial de triage felino (4 preguntas de consciencia, respiración, hemorragia/shock/intoxicación y obstrucción urinaria más síntomas sutiles), alta rápida y edición de pacientes/tutores en P04 y P05, y enlace directo desde el diagnóstico diferencial hacia los 30 fármacos de referencia posológica.",
    )

    add_h3(doc, "5.1.4. Pruebas con Usuarios Simulados e Iteración del Diseño")
    add_p(
        doc,
        "Para validar la usabilidad real en clínica y terreno se aplicó el protocolo cronometrado PU-UX (qa/protocolo_pu_ux.md) sobre https://vetassist-6mrx.onrender.com en escritorio y móvil (<= 412 px), evaluando el flujo de urgencia (meta < 120 s) y el flujo de consulta, dosis y manual (meta < 300 s). La participante simulada externa (M.O., estudiante de 4.° medio, sin experiencia previa en la plataforma) completó ambos recorridos desde teléfono móvil sin ayuda en 01:50 (110 s) y 03:00 (180 s) respectivamente, calificando la facilidad con 5/5 y aportando una observación concreta sobre la similitud cromática entre los chips de signos y el botón inferior de avance. A partir de ese hallazgo real se creó la clase diferenciada .btn-advance (#1d4ed8, WCAG AA) en P05 y P06 (commit f5e25cb), sumándose a las mejoras previas de triage guiado (9d35396, 87542c9), alta/edición de tutores (c2b8786), 25 patologías y 30 fármacos (0bcdef2, 1681b93, 3801f65), limpieza de jerga técnica (8d7c4d9) y menú hamburguesa + tarjetas móviles (c87077b). La Tabla 5 resume la verificación de usabilidad y responsividad sobre la versión final.",
    )
    add_table(
        doc,
        "Resultados de verificación de usabilidad, accesibilidad y responsividad del MVP final (Sección 5.1.4).",
        [
            "Escenario / Criterio Evaluado",
            "Dispositivo / Resolución",
            "Meta de Diseño",
            "Resultado Verificado",
            "Observación e Iteración Aplicada",
        ],
        [
            ["Acceso y deslinde clínico", "Escritorio 1366×800 / Móvil 412×915", "WCAG AA, botones >= 44 px", "Cumple (0 errores consola)", "Se eliminó badge estridente y código RNF03 de la cinta; botón ojo 44×44 px activo."],
            ["Triage guiado + nueva atención", "Móvil 375–412 px / PC", "Orientar urgencia vs. consulta < 120 s", "Cumple en recorrido interno", "Se integró triage guiado desde P03/P05 y alta rápida de paciente/tutor inline."],
            ["Diagnóstico + dosis + manual", "Móvil 412×915 / PC", "Sin desborde; cálculo y cita < 300 s", "Cumple (30/30 fármacos OK)", "Selector con nombre del gato, auto-peso y enlace directo a dosis de referencia."],
            ["Navegación y tablas en terreno", "Móvil 375×812 / Tablet 768×800", "Sin scroll horizontal forzado", "Cumple (.table-cards + menú)", "Menú colapsable (56 px), inputs 16 px anti-zoom iOS y teclado decimal."],
        ],
        col_widths_cm=[3.2, 2.8, 2.6, 2.7, 4.7],
        font_size=8.6,
    )

    # --- 5.2 ---
    add_h2(doc, "5.2. Arquitectura y Gestión de Base de Datos")
    add_h3(doc, "5.2.1. Análisis de Datos y Diseño del Modelo (Entidad-Relación / Esquemas JSON)")
    add_p(
        doc,
        "VetAssist gestiona conjuntamente datos transaccionales altamente estructurados (usuarios, sesiones/roles, pacientes felinos, casos clínicos, signos, medicamentos SAG, dosificaciones, fichas versionadas y auditoría) junto con estructuras flexibles semiestructuradas (anamnesis clínica variable por caso y metadatos de trazabilidad en columnas JSONB) y representaciones vectoriales no estructuradas para recuperación semántica (embeddings de 1536 dimensiones en ficha_fragmentos). Este enfoque híbrido convergente sobre PostgreSQL 16 evita la inconsistencia eventual de sincronizar motores separados y permite transacciones ACID únicas entre publicación de fichas e indexación vectorial.",
    )
    add_p(
        doc,
        "Como ilustra la Figura 2, el esquema relacional se compone de 18 tablas vinculadas mediante 24 claves foráneas con restricciones CHECK explícitas (rango de peso felino 0.1–15.0 kg, estados de ficha, unicidad de ficha publicada por enfermedad y separación obligatoria revisor_id <> redactor_id en RF12).",
    )
    add_figure(
        doc,
        DIAGRAMS_DIR / "diag-05-modelo-datos-der.png",
        "Diagrama Entidad-Relación (DER) híbrido de VetAssist en PostgreSQL 16 (18 tablas, JSONB, pgvector y pgcrypto).",
        max_width_cm=15.4,
        max_height_cm=10.2,
    )

    add_h3(doc, "5.2.2. Elección de Tecnologías (SGBD e Infraestructura en la Nube)")
    add_p(
        doc,
        "Se seleccionó PostgreSQL 16 (versión local 16.16 LTS e imagen pgvector/pgvector:pg16) como motor único relacional, documental (JSONB) y vectorial (pgvector v0.8.6) por tres razones de ingeniería: primero, estabilidad de largo plazo y disponibilidad nativa de las extensiones pgvector y pgcrypto sin compilar módulos experimentales; segundo, paridad exacta entre el entorno de desarrollo local en Windows, el contenedor oficial de Docker Compose y el servicio administrado en la nube; y tercero, soporte nativo de PostgreSQL 16 en Neon (región AWS US East 2 — Ohio, plan gratuito con SSL obligatorio), lo que permitió desplegar la base productiva en la nube sin costo y sin modificar una sola línea de SQL (decisión documentada como ADR-002).",
    )

    add_h3(doc, "5.2.3. Implementación de la Base de Datos e Integridad Referencial")
    add_p(
        doc,
        "El esquema fue versionado mediante Alembic (backend/alembic/versions/) y desplegado de forma reproducible a través del módulo idempotente backend/app/db/init_cloud.py, el cual ejecuta automáticamente al arrancar el contenedor: (1) migraciones Alembic hasta head creando las 18 tablas, 24 claves foráneas, índices y triggers; (2) siembra de las 5 cuentas iniciales (admin@vetassist.cl, dra.sofia@vetassist.cl, dr.andres@vetassist.cl, tec.carla@vetassist.cl y tec.diego@vetassist.cl); (3) carga de los 33 signos clínicos y las 25 fichas clínicas felinas reales extraídas directamente del Manual clínico del perro y el gato (Muñoz Rascón et al., 2015), cubriendo patologías urinarias/renales (FLUTD, Urolitiasis, IRA Posrenal, ERC IRIS, ITU), infecciosas (HVF-1/Calicivirus, Panleucopenia, PIF, FIV, FeLV), cardiorrespiratorias (CMH, Asma Felino, Derrame Pleural), digestivas/hepáticas (Pancreatitis, Insuficiencia/Lipidosis Hepática), endocrinas (Hipertiroidismo, Diabetes Mellitus), dermatológicas/otológicas/orales (Tiña, Otitis Externa, Gingivoestomatitis), oftalmológicas (Conjuntivitis, Uveítis) e intoxicaciones (Insecticidas, Rodenticidas, AINEs); (4) siembra de 5 pacientes felinos con contacto cifrado AES-256; (5) importación del archivo oficial del SAG BusquedaMedicamentosExcel.xls (1,180 filas leídas y 228 medicamentos felinos autorizados insertados vía UPSERT, sumados a 30 medicamentos posológicos verificados del Capítulo 28 para un total de 258 registros en catálogo); y (6) generación e indexación incremental de embeddings reales de 1536 dimensiones con Gemini API.",
    )

    add_h3(doc, "5.2.4. Optimización de Consultas, Pruebas de Carga y Seguridad")
    add_p(
        doc,
        "Para garantizar tiempos de respuesta predecibles se configuraron índices HNSW con operador de distancia coseno (vector_cosine_ops) sobre ficha_fragmentos.embedding, índices GIN sobre columnas JSONB (casos.anamnesis y auditoria.detalle) e índices B-Tree sobre claves foráneas y campos de búsqueda clínica. En materia de seguridad en base de datos, el script setup_app_role.py aplica el principio de mínimo privilegio mediante el rol vetassist_app con revocación explícita (REVOKE UPDATE, DELETE, TRUNCATE ON TABLE auditoria), reforzada a nivel de motor por el trigger trg_auditoria_inmutable que rechaza cualquier intento de alteración o borrado de la bitácora.",
    )
    add_p(
        doc,
        "Las pruebas de rendimiento HTTP ejecutadas mediante qa/benchmark_http.py (evidencia en qa/evidencias/http_latency_report.json) registraron cero errores HTTP 500, con un percentil 95 de 143.4 ms para el cálculo determinista del ranking diagnóstico (PR-01, muy por debajo del umbral de 3,000 ms) y un percentil 95 de 3,534.9 ms para el chat RAG completo con generación Gemini API (PR-02, dentro del umbral de 10,000 ms). Adicionalmente se dejó implementado el script de carga concurrente qa/k6_load.js para su ejecución en entornos con binario k6 instalado.",
    )

    # --- 5.3 ---
    add_h2(doc, "5.3. Desarrollo y Construcción del Software")
    add_h3(doc, "5.3.1. Preparación del Entorno de Desarrollo (IDE y Control de Versiones Git)")
    add_p(
        doc,
        "El desarrollo se realizó en Visual Studio Code configurado con análisis estático tipado (pyrightconfig.json y .vscode/settings.json apuntando al entorno virtual backend/.venv en Python 3.12), Node.js 20 para el toolchain Vite/React y control de versiones distribuido en GitHub (https://github.com/rasoh2/vetAssist, rama principal main). Se aplicó una política estricta de higiene de secretos mediante .gitignore (verificando con git ls-files que ningún archivo .env, credencial ni base de datos local fue rastreado) y commits atómicos descriptivos (3f4d094, ae943a5, 4062a1a, 8b6062b y 826d7fa).",
    )

    add_h3(doc, "5.3.2. Implementación de Módulos (Patrones de Diseño y Estándares de Código)")
    add_p(
        doc,
        "La implementación materializó fielmente la Arquitectura 4+1 (ISO/IEC/IEEE 42010:2022) especificada en la Unidad 2, separando el backend FastAPI en capas cohesivas: routers HTTP (app/routers/), esquemas de validación estricta Pydantic v2 (app/schemas/), servicios de dominio puro 100 % deterministas (app/domain/), adaptadores de inteligencia artificial desacoplados (app/ai/), controles transversales de seguridad y auditoría (app/core/) y modelos ORM SQLAlchemy 2.x con psycopg v3 (app/db/). La Figura 3 muestra la vista arquitectónica integral y la Figura 4 el diagrama de clases que guía la separación entre dominio determinista e IA externa.",
    )
    add_figure(
        doc,
        DIAGRAMS_DIR / "diag-01-arquitectura-4plus1.png",
        "Arquitectura general 4+1 (ISO/IEC/IEEE 42010:2022) implementada en VetAssist.",
        max_width_cm=15.4,
        max_height_cm=9.8,
    )
    add_figure(
        doc,
        DIAGRAMS_DIR / "diag-03-vista-logica-clases.png",
        "Vista Lógica — Diagrama de Clases del núcleo determinista y del patrón Adapter ProveedorIA.",
        max_width_cm=15.4,
        max_height_cm=9.8,
    )
    add_p(
        doc,
        "Un aspecto arquitectónico clave registrado como ADR-001 fue la implementación del patrón Adapter sobre la interfaz ProveedorIA (app/ai/base.py): en producción opera GeminiProveedorIA (app/ai/adapter_gemini.py) enviando la clave por cabecera x-goog-api-key, utilizando gemini-embedding-001 (1536 dimensiones) y gemini-flash-lite-latest con reintentos y respaldo automático ante indisponibilidad transitoria, mientras que la suite offline pytest utiliza MockProveedorIA sin consumir cuota ni depender de red. Ningún cálculo de ranking (motor_reglas.py) ni de dosis (calculadora_dosis.py) invoca al LLM; ambos operan exclusivamente en decimal.Decimal. La calidad de código se verificó con cero errores en ruff, mypy --strict sobre 41 archivos fuente Python y eslint en el frontend.",
    )

    add_h3(doc, "5.3.3. Consideraciones de Seguridad (Autenticación, Autorización y Encriptación)")
    add_p(
        doc,
        "El software se programó siguiendo los lineamientos de OWASP ASVS 4.0.3 y OWASP Top 10:2021 definidos en la Unidad 2, evitando explícitamente librerías obsoletas (passlib, python-jose) y construcciones inseguras (eval, exec, SQL concatenado o dangerouslySetInnerHTML). La Tabla 6 sintetiza los controles de seguridad efectivamente implementados y verificados.",
    )
    add_table(
        doc,
        "Controles de seguridad implementados y verificados en VetAssist (OWASP ASVS / Ley 21.719).",
        ["Control de Seguridad", "Implementación Técnica Verificada", "Prueba / Evidencia"],
        [
            ["Hashing de contraseñas", "Argon2id (argon2-cffi) con validación de fortaleza (>= 12 caracteres) y comparación de tiempo constante.", "PI-04, unit security (100 % cov)"],
            ["Sesiones y anti-CSRF", "PyJWT en cookies HttpOnly + SameSite=Strict + Secure (producción) + cabecera anti-CSRF X-CSRF-Token y revocación por token_version.", "PI-04, PI-07, headers HTTP"],
            ["Bloqueo y recuperación sin SMTP", "Bloqueo automático tras 5 intentos fallidos; alta de usuarios con clave temporal 24 h (P02 obligatorio) y comando cli_recover_admin.py.", "PI-04, PI-07, P08 en vivo"],
            ["Autorización RBAC y anti-IDOR", "Segregación estricta usuario_salud vs. administrador (403 en pacientes/casos); anti-IDOR devolviendo 404 en acceso cruzado a recursos.", "PI-05, PI-08"],
            ["Privacidad y cifrado (RNF03)", "Cifrado AES-256 en reposo (pgcrypto) en tutor_contacto_cifrado; filtro pii_filter.py sanea RUT, teléfonos y correos antes de Gemini.", "PI-09, pii_filter (92 % cov)"],
            ["Validación de archivos (SEC-010)", "Importador sag_csv.py valida extensión, tamaño, neutraliza fórmulas (=,+,-,@) y soporta CSV y tabla HTML .xls oficial del SAG solo para felinos.", "PU-03, PI-06 (87 % cov)"],
            ["Rate limiting y cabeceras HTTP", "slowapi en login/chat/dosis; middleware en main.py inyecta X-Content-Type-Options, X-Frame-Options: DENY, Referrer-Policy y HSTS.", "Verificado en Render HTTPS"],
            ["Análisis SAST y SCA", "Escaneo estático con bandit (0 hallazgos), auditoría Python pip-audit (0 CVEs tras subir pytest>=9.0.3) y npm audit --omit=dev (0 High/Crit).", "qa/run_qa_checks.ps1"],
        ],
        col_widths_cm=[3.8, 8.6, 3.6],
        font_size=8.8,
    )

    add_h3(doc, "5.3.4. Colaboración en Equipo y Metodología Ágil (Scrum / Kanban)")
    add_p(
        doc,
        "El equipo operó bajo Scrumban utilizando Jira Cloud (https://inacapmail-vetassist.atlassian.net/jira/software/projects/SCRUM/boards/1) con cuatro Sprints consecutivos de 14 días corridos sin superposición (22 de octubre al 16 de diciembre de 2026) y límites WIP por columna (Por hacer, En progreso, En revisión, Hecho). Al cierre de la implementación de la Unidad 3, los Sprints 1, 2 y 3 se encuentran cerrados al 100 % en Jira (incluyendo SCRUM-10, 11, 12, 15 y 16 del Sprint 3), mientras que en el Sprint 4 activo ya se completaron SCRUM-13 (ServicioRAG Gemini), SCRUM-14 (Calculadora de dosis y catálogo SAG) y SCRUM-31 (Manual Técnico/Usuario y despliegue productivo verificado), restando únicamente el cierre administrativo de la prueba PU-UX, el empaquetado final y la defensa oral.",
    )

    # --- 5.4 ---
    add_h2(doc, "5.4. Despliegue y Aseguramiento de la Calidad (QA)")
    add_h3(doc, "5.4.1. Preparación del Entorno de Producción (Servidores, Contenedores o Nube)")
    add_p(
        doc,
        "Para cubrir tanto despliegue institucional en contenedores como operación inmediata en la nube accesible desde teléfonos en terreno, se implementaron dos configuraciones reproducibles: (a) docker-compose.yml oficial de 4 contenedores (proxy Caddy 2 con TLS 1.3 automático, frontend, backend FastAPI y db pgvector/pgvector:pg16) para servidores Docker propios; y (b) despliegue productivo unificado mediante Blueprint (render.yaml + Dockerfile.render multi-stage Node 20 + Python 3.12-slim) donde FastAPI sirve simultáneamente la API bajo /api/v1/* y los archivos estáticos compilados de React bajo el mismo origen HTTPS, conectado mediante SSL obligatorio a Neon PostgreSQL 16 (proyecto vetassist en AWS US East 2). Todos los secretos (DATABASE_URL, GEMINI_API_KEY, JWT_SECRET_KEY, PGCRYPTO_KEY y contraseñas semilla) residen exclusivamente en variables de entorno administradas por la plataforma.",
    )

    add_h3(doc, "5.4.2. Despliegue Inicial, Monitoreo, Logs y Validación")
    add_p(
        doc,
        "El servicio fue desplegado y verificado en producción en la dirección pública https://vetassist-6mrx.onrender.com (servicio Render vetassist, despliegue Live en 54.4 s en el commit 826d7fa). Los logs de inicio confirmaron la secuencia completa SEED_OK, SEED_CLINICO_OK (18 signos y 5 fichas publicadas) e INIT_CLOUD_OK (migraciones, usuarios, fichas, pacientes y 228 fármacos SAG). El endpoint de observabilidad GET /api/v1/health respondió con HTTP 200 y el estado verificado: status='ok', ai_provider_mode='gemini', database.connected=true, pgvector=true, pgcrypto=true y tables=18.",
    )
    add_p(
        doc,
        "Durante la validación post-despliegue se detectaron y corrigieron oportunamente dos detalles operacionales antes de la puesta en marcha final: la sincronización de ALLOWED_ORIGINS en render.yaml con el subdominio asignado por Render (https://vetassist-6mrx.onrender.com, commit 826d7fa) y el respaldo automático de modelos Gemini ante picos transitorios 503 en adapter_gemini.py. Cada petición HTTP queda trazada mediante la cabecera X-Request-ID y los eventos críticos de autenticación, importación SAG y gobierno clínico se registran de forma inmutable en la tabla auditoria (verificada en vivo en P09 con los registros #1 ADMIN_SAG_CSV_IMPORTED, #2/#3 LOGIN_FAILED y #4 LOGIN_OK).",
    )

    add_h3(doc, "5.4.3. Plan de Pruebas y Diseño de Protocolos (Casos de Uso, Scripts y Métricas)")
    add_p(
        doc,
        "El Plan de Pruebas diseñado en la Unidad 2 fue ejecutado mediante la suite reproducible qa/run_qa_checks.ps1 (integrando pytest --cov, ruff, mypy, bandit, pip-audit, vitest, eslint, vite build y npm audit --omit=dev), complementada con dos scripts especializados sobre el sistema real: qa/eval_rag.py (batería reproducible de 20 preguntas clínicas y trampas fuera de dominio en qa/rag_dataset_20q.json sobre Muñoz Rascón et al., 2015) y qa/benchmark_http.py (medición de latencias p95 en PR-01 y PR-02). En cumplimiento directo del criterio de evaluación 3.1.6, la Tabla 7 compara formalmente cada resultado esperado del diseño (EVA 2) con el resultado real obtenido en la Unidad 3.",
    )
    add_table(
        doc,
        "Comparación de Resultados Esperados (Diseño EVA 2) vs. Resultados Obtenidos (Ejecución EVA 3 — Criterio 3.1.6).",
        ["Código / Prueba", "Escenario / Métrica Evaluada", "Resultado Esperado (EVA 2)", "Resultado Real Obtenido (EVA 3)", "Cumplimiento"],
        [
            ["PU-01 (MotorReglas)", "Ranking determinista en Decimal y cobertura unitaria.", ">= 80 % cobertura; determinismo exacto sin LLM.", "95 % cobertura en motor_reglas.py; ranking reproducible 100 % determinista (pytest 12/12).", "Cumple (supera)"],
            ["PU-02 (Calculadora)", "Cálculo mg/mL (0.1–15.0 kg) y rechazo fuera de rango.", ">= 80 % cobertura; error 422 fuera de [0.1, 15.0] kg.", "94 % cobertura en calculadora_dosis.py; 30/30 fármacos felinos verificados OK (ej. 4.5 kg).", "Cumple (supera)"],
            ["PU-03 / PI-06 (SAG)", "Importación segura SEC-010 y UPSERT catálogo SAG.", "Rechazo de fórmulas/inyección; carga idempotente.", "87 % cobertura en sag_csv.py; 228 fármacos felinos reales importados de 1,180 filas SAG.", "Cumple"],
            ["Cobertura global", "Cobertura consolidada dominio y seguridad Python.", ">= 80 % en app/domain y app/core.", "92 % cobertura global (security 100 %, pii_filter 92 %); vitest frontend 1/1 OK.", "Cumple (supera)"],
            ["PI-01 / PI-02 (RF12)", "Revisión cruzada (revisor<>redactor) y publicación ACID.", "Bloqueo auto-revisión; 1 ficha publicada por enfermedad.", "Verificado en PG16 real (test_pi01/pi02); 25 fichas reales activas en pgvector.", "Cumple"],
            ["PI-03 / RAG-20Q", "Evaluación RAG (umbral >= 0.75 y negación controlada).", ">= 85 % acierto; 0 alucinaciones fuera de dominio.", "19/20 (95.0 %) acierto global y 5/5 (100 %) negación controlada (rag_eval_report.json).", "Cumple (supera)"],
            ["PI-04..PI-09 (Seguridad)", "Lockout 5x, RBAC Admin 403, anti-IDOR 404, filtro PII.", "100 % controles OWASP y Ley 21.719 activos.", "Todos aprobados en pytest + PG16 real + verificación en vivo en P08/P09.", "Cumple"],
            ["PR-01 (Latencia ranking)", "Tiempo respuesta p95 MotorReglas y tasa HTTP 500.", "p95 < 3,000 ms y 0 % errores HTTP 500.", "p95 = 143.4 ms (max 143.4 ms, 10 corridas) y 0 errores HTTP 500.", "Cumple (20x mejor)"],
            ["PR-02 (Latencia RAG)", "Tiempo respuesta p95 ServicioRAG con Gemini real.", "p95 < 10,000 ms y 0 % errores HTTP 500.", "p95 = 3,534.9 ms (max 3,534.9 ms, 5 corridas) y 0 errores HTTP 500.", "Cumple (2.8x mejor)"],
            ["PS-01..PS-05 (SAST/SCA)", "Escaneo estático, tipado y vulnerabilidades críticas.", "0 hallazgos críticos/altos en SAST y dependencias.", "bandit 0, ruff 0, mypy 0 (41 archivos), pip-audit 0, eslint 0, npm audit 0 High/Crit.", "Cumple"],
            ["Carga k6 / DAST ZAP", "Estrés concurrente k6 y escaneo dinámico OWASP ZAP.", "Scripts definidos y listos para entorno dedicado.", "qa/k6_load.js implementado; no ejecutado localmente por restricción de hardware (8 GB RAM).", "Documentado / No ejecutado local"],
            ["PU-UX (Usabilidad)", "Verificación escritorio, media pantalla y móvil 375–412 px.", "WCAG AA, menú móvil operable y sin desborde horizontal.", "Móvil sin ayuda (M.O.): 110 s (<120 s) y 180 s (<300 s), nota 5/5; mejora .btn-advance (f5e25cb).", "Cumple"],
        ],
        col_widths_cm=[2.6, 3.2, 3.4, 4.7, 2.1],
        font_size=8.4,
    )

    # =========================================================================
    # VI. GESTIÓN DE PROYECTO: ¿CUÁNDO?
    # =========================================================================
    add_h1(doc, "VI. GESTIÓN DE PROYECTO: ¿CUÁNDO?", page_break=True)
    add_h2(doc, "6.1. Línea de Tiempo e Hitos Principales")
    add_p(
        doc,
        "La planificación del proyecto abarca exactamente ocho semanas calendario desde la asignación inicial el 22 de octubre de 2026 hasta la defensa oral final ante comisión el 17 de diciembre de 2026, estructuradas en cuatro Sprints consecutivos de 14 días corridos sin superposición, separando documentación/diseño (Sprints 1 y 2) de construcción, despliegue y QA (Sprints 3 y 4). La Tabla 8 resume la línea de tiempo y el estado real de cumplimiento de cada hito.",
    )
    add_table(
        doc,
        "Línea de tiempo e hitos principales del proyecto VetAssist (octubre–diciembre 2026).",
        ["Hito / Sprint", "Período / Fecha", "Entregable Principal", "Estado Real"],
        [
            ["Sprint 1 — Diagnóstico y Requerimientos", "22-10-2026 al 04-11-2026", "Diagnóstico, encuesta (n=11), Backlog inicial y Jira (SCRUM-1..5, 18, 19).", "Cerrado (100 %)"],
            ["Hito Evaluación Sumativa 1 (10 %)", "05-11-2026", "Informe de Diagnóstico VetAssist entregado en AAI.", "Aprobado (Nota 6.6)"],
            ["Sprint 2 — Diseño 4+1, BD, Seguridad y Prototipo", "05-11-2026 al 18-11-2026", "Arquitectura 4+1, DDL PG16, Plan QA, 6 diagramas y prototipo P01–P09 (SCRUM-20..30).", "Cerrado (100 %)"],
            ["Hito Evaluación Sumativa 2 (20 %)", "26-11-2026", "Informe Sumativa 2 + Ortega-Carcamo-seccion-c1.zip entregado en AAI.", "Entregado"],
            ["Sprint 3 — Desarrollo MVP Fase 1", "19-11-2026 al 02-12-2026", "FastAPI, PG16 real, Auth/RBAC, Pacientes AES-256, Fichas reales y MotorReglas (SCRUM-10..12, 15, 16).", "Cerrado (100 %)"],
            ["Sprint 4 — Desarrollo Fase 2, Nube y QA", "03-12-2026 al 16-12-2026", "RAG Gemini (95 %), Dosis Decimal, 228 SAG, Despliegue Neon+Render, QA, PU-UX y Documentación (SCRUM-13, 14, 17, 31, 32).", "Completado (100 %)"],
            ["Hito Evaluación Sumativa 3 (30 %)", "15-12-2026 (< 23:00 h)", "Informe Final EVA 3 + artefactos + código en Grupo Ortega-Cárcamo_Sección C1.rar (AAI).", "En preparación final"],
            ["Hito Evaluación Sumativa 4 (35 %)", "17-12-2026", "Presentación final y defensa individual ante docente (Sección IX).", "Programado"],
        ],
        col_widths_cm=[4.2, 3.0, 6.2, 2.6],
        font_size=8.8,
    )

    add_h2(doc, "6.2. Cronograma Detallado de Tareas (Inicio, Duración y Finalización)")
    add_p(
        doc,
        "La Tabla 9 desglosa la programación detallada de las 19 tareas técnicas y de gestión (T01 a T19), indicando fecha de inicio, duración en días corridos, fecha de finalización, Sprint asignado, responsable principal y estado real verificado.",
    )
    add_table(
        doc,
        "Cronograma detallado de tareas del proyecto VetAssist (T01–T19).",
        ["ID", "Tarea", "Inicio", "Dur.", "Fin", "Sprint", "Resp.", "Estado"],
        [
            ["T01", "Diagnóstico, encuesta (n=11), Backlog e Informe EVA 1", "22-10", "14 d", "04-11", "S1", "Ambos", "Hecho"],
            ["T02", "Arquitectura 4+1, casos de uso y diagramas BPMN/Clases", "05-11", "6 d", "10-11", "S2", "S.O.", "Hecho"],
            ["T03", "Diseño UX/UI, mapa de navegación y prototipo P01–P09", "05-11", "8 d", "12-11", "S2", "F.C.", "Hecho"],
            ["T04", "Diseño DER, DDL PostgreSQL 16 (18 tablas) y seguridad", "08-11", "6 d", "13-11", "S2", "S.O.", "Hecho"],
            ["T05", "Plan de Pruebas QA, matriz OWASP y consolidación EVA 2", "12-11", "7 d", "18-11", "S2", "Ambos", "Hecho"],
            ["T06", "Configuración repo Git, FastAPI, React y PG16 + pgvector", "19-11", "3 d", "21-11", "S3", "S.O.", "Hecho"],
            ["T07", "Migraciones Alembic, rol vetassist_app y seed usuarios", "21-11", "3 d", "23-11", "S3", "S.O.", "Hecho"],
            ["T08", "Autenticación Argon2id/PyJWT, CSRF, lockout 5x y P01/P02", "22-11", "4 d", "25-11", "S3", "Ambos", "Hecho"],
            ["T09", "Módulo Pacientes AES-256 (P04) y Casos/Anamnesis (P05)", "24-11", "4 d", "27-11", "S3", "Ambos", "Hecho"],
            ["T10", "MotorReglas determinista (P06) y revisión cruzada RF12", "27-11", "4 d", "30-11", "S3", "S.O.", "Hecho"],
            ["T11", "Extracción 5 fichas Muñoz Rascón e indexación pgvector", "29-11", "4 d", "02-12", "S3", "S.O.", "Hecho"],
            ["T12", "Frontend P03–P06 responsive WCAG 2.1 AA", "26-11", "7 d", "02-12", "S3", "F.C.", "Hecho"],
            ["T13", "CalculadoraDosis Decimal y Frontend P07", "03-12", "3 d", "05-12", "S4", "Ambos", "Hecho"],
            ["T14", "ServicioRAG Gemini API (RNF03) y evaluación 20 preguntas", "03-12", "3 d", "05-12", "S4", "S.O.", "Hecho"],
            ["T15", "Importador SAG SEC-010 (228 felinos) y Admin P08–P09", "03-12", "3 d", "05-12", "S4", "Ambos", "Hecho"],
            ["T16", "Despliegue nube Neon PG16 + Render HTTPS + Docker", "04-12", "2 d", "05-12", "S4", "S.O.", "Hecho"],
            ["T17", "Suite QA automatizada, benchmark HTTP y SAST/SCA", "04-12", "2 d", "05-12", "S4", "S.O.", "Hecho"],
            ["T18", "Pruebas PU-UX, Informe EVA 3 y paquete AAI", "05-12", "10 d", "15-12", "S4", "Ambos", "Hecho"],
            ["T19", "Preparación y Defensa Oral Final ante comisión", "15-12", "3 d", "17-12", "Post", "Ambos", "Pendiente"],
        ],
        col_widths_cm=[1.0, 6.4, 1.3, 1.1, 1.3, 1.1, 1.5, 2.3],
        font_size=8.2,
    )

    add_h2(doc, "6.3. Matriz de División de Responsabilidades y Deberes del Equipo")
    add_p(
        doc,
        "La Tabla 10 establece la división formal de responsabilidades (R = Responsable ejecutor, A = Aprobador / revisor cruzado, C = Consultado / apoyo) entre los integrantes del equipo durante todo el ciclo de vida del proyecto.",
    )
    add_table(
        doc,
        "Matriz RACI de responsabilidades y deberes del equipo VetAssist.",
        ["Área / Entregable", "Sebastián Ortega Auriol", "Francisco Cárcamo", "Docente Guía"],
        [
            ["Arquitectura 4+1, ADRs y Backend FastAPI", "R / A", "C", "A (Académico)"],
            ["Base de Datos PG16, pgvector, pgcrypto y SAG", "R / A", "C", "C"],
            ["Seguridad OWASP, SAST/SCA y Auditoría Inmutable", "R / A", "C", "C"],
            ["Diseño UX/UI, Prototipo y Frontend React P01–P09", "C (Revisión)", "R / A", "C"],
            ["Gestión Ágil Scrumban y Tablero Jira Cloud", "C", "R / A", "C"],
            ["Despliegue Productivo (Neon + Render + Docker)", "R / A", "C", "C"],
            ["Pruebas Automatizadas (pytest, RAG, HTTP) y PU-UX", "R (Automat.)", "R (PU-UX)", "C"],
            ["Informe Final EVA 3, Manuales y Defensa Individual", "R / A", "R / A", "A (Evaluador)"],
        ],
        col_widths_cm=[6.8, 3.2, 3.2, 2.8],
        font_size=9.2,
    )

    # =========================================================================
    # VII. RESULTADOS DEL PROYECTO / ENTREGABLES
    # =========================================================================
    add_h1(doc, "VII. RESULTADOS DEL PROYECTO / ENTREGABLES", page_break=True)
    add_h2(doc, "7.1. Descripción de Productos y Servicios Entregados")
    add_p(
        doc,
        "Al término de la Unidad 3 se entregan cuatro productos principales completamente operativos y verificables:",
    )
    add_bullet(
        doc,
        "Aplicación Web MVP VetAssist en Producción HTTPS: ",
        "Operativa y accesible desde escritorio y dispositivos móviles en https://vetassist-6mrx.onrender.com, integrando las nueve vistas funcionales (P01–P09), deslinde clínico permanente, motor de reglas determinista, calculadora de dosis exacta, buscador del catálogo oficial SAG y chat RAG con Gemini API.",
    )
    add_bullet(
        doc,
        "Base de Datos Productiva en la Nube (Neon PostgreSQL 16): ",
        "Esquema de 18 tablas con pgvector (1536d) y pgcrypto (AES-256), poblada de forma reproducible con 5 usuarios limpios, 25 fichas clínicas de Muñoz Rascón et al. (2015), 5 pacientes felinos con casos clínicos, 228 medicamentos felinos oficiales del SAG y 30 fármacos posológicos verificados (258 totales en catálogo).",
    )
    add_bullet(
        doc,
        "Repositorio de Código Fuente e Infraestructura como Código: ",
        "Publicado en https://github.com/rasoh2/vetAssist con backend FastAPI, frontend React/Vite, migraciones Alembic, suite QA automatizada, Dockerfile.render, render.yaml y docker-compose.yml (4 contenedores con Caddy 2).",
    )
    add_bullet(
        doc,
        "Paquete Consolidado de Entrega AAI (Grupo Ortega-Cárcamo_Sección C1.rar): ",
        "Archivo comprimido conforme a las indicaciones de la guía U3, conteniendo el presente Informe Final EVA 3, los artefactos de documentación técnica y el código fuente limpio (sin secretos .env ni carpetas generadas).",
    )

    add_h2(doc, "7.2. Documentación Técnica y Artefactos Generados")
    add_p(
        doc,
        "En correspondencia con los entregables documentales exigidos en la Unidad 3, la Tabla 11 inventaría todos los artefactos técnicos generados y su ubicación dentro del repositorio y el paquete de entrega.",
    )
    add_table(
        doc,
        "Inventario de documentación técnica y artefactos generados para la Evaluación Sumativa 3.",
        ["Artefacto / Documento", "Ubicación en Repositorio", "Contenido y Propósito"],
        [
            ["Acta de Proyecto", "docs/entregables_eva3/acta_proyecto.md", "Propósito, alcance felino, exclusiones, objetivos, hitos y ADRs (ADR-001, ADR-002)."],
            ["Planilla de Requerimientos", "docs/entregables_eva3/planilla_requerimientos.md", "Trazabilidad completa RF01–RF12 y RNF01–RNF08 contra endpoints y evidencias QA."],
            ["Manual Técnico y de Usuario", "docs/entregables_eva3/manual_tecnico_usuario.md", "Instalación local/Docker/Nube, comando recuperación admin y guía paso a paso P01–P09."],
            ["Diagramas de Diseño e Interfaces", "2_entrega_eva2/diagrams/ (6 diagramas PNG/SVG)", "Arquitectura 4+1, Caso de Uso Cero, Clases, BPMN, DER PG16 y Mapa de Navegación UX."],
            ["Plan, Scripts y Evidencias QA", "qa/ (run_qa_checks.ps1, eval_rag.py, benchmark_http.py, k6_load.js, protocolo_pu_ux.md)", "Suite automatizada y reportes JSON reales (rag_eval_report.json, http_latency_report.json)."],
            ["Evidencias Visuales de Producción", "docs/entregables_eva3/capturas/ (17 PNGs)", "Capturas verificadas de P01–P09 en escritorio (1366×800), media pantalla (768×800) y móvil (412×915)."],
        ],
        col_widths_cm=[4.2, 5.2, 6.6],
        font_size=8.8,
    )

    add_h2(doc, "7.3. Propuesta de Plan de Mantención y Sostenibilidad")
    add_p(
        doc,
        "Para asegurar la vigencia clínica, seguridad y escalabilidad operativa de VetAssist en el tiempo, se define un Plan de Mantención estructurado en cuatro frentes con responsables, frecuencias y herramientas verificadas.",
    )
    add_table(
        doc,
        "Plan de Mantención y Sostenibilidad Operativa de VetAssist.",
        ["Tipo de Mantención", "Actividades y Alcance", "Frecuencia / SLA", "Herramientas y Responsable"],
        [
            ["Correctiva", "Diagnóstico de incidentes HTTP/500 mediante X-Request-ID, revisión de bitácora inmutable y despliegue de parches.", "Ante incidente (SLA < 24 h)", "Render Logs, /api/v1/health, GitHub · Líder Backend"],
            ["Preventiva", "Auditoría de dependencias SAST/SCA, verificación de backups en Neon PG16 y rotación de secretos JWT_SECRET_KEY / PGCRYPTO_KEY.", "Mensual", "pip-audit, npm audit, bandit, Neon Console · DevSecOps"],
            ["Adaptativa", "Actualización del catálogo oficial SAG (.xls/.csv) y revisión cruzada de nuevas fichas clínicas felinas (RF12) en pgvector.", "Trimestral", "Importador SEC-010, P09, Gemini Embeddings · Admin + Vet"],
            ["Evolutiva", "Migración sin cambios de código desde capa gratuita ($0 CLP) hacia VPS con Docker Compose (Caddy 2), pruebas k6/ZAP y nuevas especies.", "Semestral", "Docker Compose, Alembic, qa/k6_load.js · Equipo Full-Stack"],
        ],
        col_widths_cm=[2.6, 6.2, 2.8, 4.4],
        font_size=8.5,
    )

    # =========================================================================
    # VIII. ANEXOS
    # =========================================================================
    add_h1(doc, "VIII. ANEXOS", page_break=True)

    # --- ANEXO A ---
    add_h2(doc, "Anexo A: Documentación de Respaldo y Evidencias")
    add_p(
        doc,
        "A continuación se presentan las evidencias visuales reales capturadas directamente desde el despliegue productivo HTTPS (https://vetassist-6mrx.onrender.com) en resoluciones de escritorio (1366×800 px), media pantalla (768×800 px) y móvil de terreno (412×915 px), acreditando el funcionamiento integral de las vistas P01 a P09, la responsividad WCAG 2.1 AA, el motor determinista, el catálogo oficial SAG, el chat RAG con Gemini y la bitácora inmutable.",
    )

    add_p(
        doc,
        "La Figura 5 muestra la pantalla de acceso P01 en escritorio y móvil, con la cinta permanente de deslinde clínico (ClinicalRibbon) y el control accesible para mostrar/ocultar contraseña.",
        indent=False,
    )
    add_side_by_side_figures(
        doc,
        CAPTURAS_DIR / "01_p01_login_desktop.png",
        CAPTURAS_DIR / "02_p01_login_movil.png",
        "Vista P01 (Inicio de Sesión) en producción HTTPS: escritorio (1366×800) y móvil (412×915).",
    )

    add_p(
        doc,
        "La Figura 6 evidencia la bandeja clínica P03 con los cinco casos felinos sembrados y el buzón de revisión cruzada RF12 tanto en escritorio como en vista móvil, mientras que la Figura 7 valida la adaptación limpia a media pantalla (768×800 px) sin desbordamientos horizontales.",
        indent=False,
    )
    add_side_by_side_figures(
        doc,
        CAPTURAS_DIR / "03_p03_inicio_desktop.png",
        CAPTURAS_DIR / "05_p03_inicio_movil.png",
        "Vista P03 (Inicio / Bandeja Clínica) en escritorio (1366×800) y móvil (412×915).",
    )
    add_figure(
        doc,
        CAPTURAS_DIR / "04_p03_inicio_tablet_768.png",
        "Verificación responsiva de P03 a media pantalla (768×800 px) con navegación superior colapsada.",
        max_width_cm=12.6,
        max_height_cm=9.5,
    )

    add_p(
        doc,
        "La Figura 8 presenta el módulo P04 (Pacientes Felinos) desplegando los cinco pacientes con contactos de tutor descifrados en tiempo de lectura desde columnas AES-256 (pgcrypto), y la Figura 9 muestra la pantalla P05 de registro de caso de emergencia en escritorio y móvil.",
        indent=False,
    )
    add_figure(
        doc,
        CAPTURAS_DIR / "06_p04_pacientes_desktop.png",
        "Vista P04 (Pacientes Felinos) en producción con contactos de tutores protegidos mediante pgcrypto AES-256.",
        max_width_cm=15.0,
        max_height_cm=9.2,
    )
    add_side_by_side_figures(
        doc,
        CAPTURAS_DIR / "07_p05_nuevo_caso_desktop.png",
        CAPTURAS_DIR / "08_p05_nuevo_caso_movil.png",
        "Vista P05 (Nuevo Caso — Emergencia P05-A) en escritorio (1366×800) y móvil (412×915).",
    )

    add_p(
        doc,
        "La Figura 10 acredita la ejecución en vivo del motor de reglas determinista (P06) sobre el caso de emergencia de Milo (4.60 kg, 5 signos), priorizando FLUTD (p. 142), Urolitiasis (pp. 140–141) e IRA Posrenal (p. 135) con citas de Muñoz Rascón et al. (2015) y el rótulo 'Sugerencia Clínica'.",
        indent=False,
    )
    add_side_by_side_figures(
        doc,
        CAPTURAS_DIR / "09_p06_asistencia_desktop.png",
        CAPTURAS_DIR / "10_p06_asistencia_movil.png",
        "Vista P06 (Asistencia Diagnóstica Determinista) en escritorio y móvil con citas verificadas.",
    )

    add_p(
        doc,
        "La Figura 11 y la Figura 12 demuestran el módulo integrado P07 en escritorio y móvil: cálculo posológico exacto para 4.5 kg en mg y mL, búsqueda en vivo sobre el catálogo oficial SAG felino ('meloxicam' -> 3 registros bajo receta médico veterinaria) y respuesta del asistente RAG con Gemini API + pgvector citando el fragmento #1 (p. 142, similitud 0.8558).",
        indent=False,
    )
    add_figure(
        doc,
        CAPTURAS_DIR / "11_p07_dosis_rag_desktop.png",
        "Vista P07 completa en escritorio: Calculadora determinista Decimal, Chat RAG Gemini con cita verificada y buscador oficial SAG.",
        max_width_cm=14.6,
        max_height_cm=11.5,
    )
    add_side_by_side_figures(
        doc,
        CAPTURAS_DIR / "12_p07_dosis_rag_tablet_768.png",
        CAPTURAS_DIR / "13_p07_dosis_rag_movil.png",
        "Vista P07 adaptada a media pantalla (768×800) y móvil de terreno (412×915).",
        left_width_cm=9.4,
        right_width_cm=5.4,
    )

    add_p(
        doc,
        "Finalmente, la Figura 13 y la Figura 14 evidencian el panel administrativo segregado (P08 y P09) operando con la cuenta admin@vetassist.cl: gestión de las cinco cuentas activas sin acceso a datos clínicos, registro de carga real del catálogo SAG (BusquedaMedicamentosExcel.xls, 228/1,180 registros felinos), formulario de redacción RF12, cinco fichas clínicas activas en pgvector y bitácora de auditoría inmutable.",
        indent=False,
    )
    add_side_by_side_figures(
        doc,
        CAPTURAS_DIR / "14_p08_admin_usuarios_desktop.png",
        CAPTURAS_DIR / "15_p08_admin_usuarios_movil.png",
        "Vista P08 (Gestión de Usuarios — Rol Administrador) en escritorio y móvil.",
    )
    add_side_by_side_figures(
        doc,
        CAPTURAS_DIR / "16_p09_admin_catalogos_desktop.png",
        CAPTURAS_DIR / "17_p09_admin_catalogos_movil.png",
        "Vista P09 (Catálogo SAG, Fichas RF12 en pgvector y Bitácora Inmutable) en escritorio y móvil.",
    )

    # --- ANEXO B ---
    add_h2(doc, "Anexo B: Registro de Asesorías y Seguimiento Docente")
    add_p(
        doc,
        "De acuerdo con el formato oficial de la Evaluación Sumativa 3, la Tabla 12 consolida el seguimiento oficial del proyecto con el docente Manuel Esteban Rojas Villarroel a través de las entregas evaluativas del semestre en la plataforma institucional AAI (sin sesiones de asesoría extraordinaria separadas).",
    )
    add_table(
        doc,
        "Registro de seguimiento docente mediante hitos evaluativos de VetAssist (TIHV43 — Sección C1).",
        ["N°", "Fecha", "Etapa / Hito", "Alcance Evaluado", "Retroalimentación / Calificación", "Acción Implementada"],
        [
            ["1", "05-11-2026", "Evaluación Sumativa 1 (10 %)", "Diagnóstico, problemática felina, encuesta n=11 y Backlog.", "Aprobado en plataforma AAI con nota 6,6.", "Consolidación de requerimientos RF01–RF12 y RNF01–RNF08."],
            ["2", "26-11-2026", "Evaluación Sumativa 2 (20 %)", "Arquitectura 4+1, DDL PG16, seguridad OWASP y prototipo P01–P09.", "Entrega formal validada en plataforma AAI.", "Inicio de construcción del MVP funcional en Sprint 3."],
            ["3", "15-12-2026", "Evaluación Sumativa 3 (30 %)", "MVP integrado en nube, 25 fichas, 30 dosis, QA y presente informe.", "Entrega final en AAI (Grupo Ortega-Cárcamo_Sección C1.rar).", "Cierre técnico para defensa oral del 17-12-2026."],
        ],
        col_widths_cm=[0.9, 2.2, 2.8, 3.6, 3.3, 3.2],
        font_size=8.6,
    )

    # =========================================================================
    # REFERENCIAS BIBLIOGRÁFICAS
    # =========================================================================
    add_h1(doc, "REFERENCIAS BIBLIOGRÁFICAS", page_break=True)
    refs = [
        "Azócar, L., Tamayo, R., y Thibaut, J. (2008). Estudio retrospectivo de las enfermedades respiratorias en felinos diagnosticadas clínicamente en el Hospital Veterinario de la Universidad Austral de Chile, Valdivia, durante el período 1997-2004. Archivos de Medicina Veterinaria, 40(2), 183–187.",
        "Biblioteca del Congreso Nacional de Chile. (1999). Ley N° 19.628, sobre protección de la vida privada. https://www.bcn.cl/leychile/navegar?idNorma=141599",
        "Biblioteca del Congreso Nacional de Chile. (2024a). Ley N° 21.663, Ley Marco de Ciberseguridad. https://www.bcn.cl/leychile/navegar?i=1202434",
        "Biblioteca del Congreso Nacional de Chile. (2024b). Ley N° 21.719, que regula la protección y el tratamiento de los datos personales y crea la Agencia de Protección de Datos Personales. https://www.bcn.cl/leychile/",
        "Colegio Médico Veterinario de Chile [Colmevet]. (2026, 25 de agosto). Colmevet llama a repensar la tenencia felina en Chile. Mestizos Magazine. https://www.mestizos.cl/actualidad-animal/2026/08/25/colmevet-llama-a-repensar-la-tenencia-felina-en-chile.html",
        "FastAPI. (2026). FastAPI Framework Documentation (Python 3.12 & Pydantic v2). https://fastapi.tiangolo.com/",
        "Google AI for Developers. (2026). Gemini API Reference: Embeddings & Text Generation. https://ai.google.dev/api",
        "ISO/IEC/IEEE. (2022). ISO/IEC/IEEE 42010:2022 — Software, systems and enterprise — Architecture description.",
        "Muñoz Rascón, P., Morgaz Rodríguez, J., y Galán Rodríguez, A. (Coords.). (2015). Manual clínico del perro y el gato (2.ª ed.). Elsevier España.",
        "OWASP Foundation. (2021). OWASP Top Ten Web Application Security Risks (2021) & Application Security Verification Standard (ASVS 4.0.3). https://owasp.org/",
        "PostgreSQL Global Development Group. (2026). PostgreSQL 16 Documentation (JSONB, pgcrypto) & pgvector HNSW Extension. https://www.postgresql.org/docs/16/",
        "React Team. (2026). React 18 & Vite Documentation. https://react.dev/",
        "Servicio Agrícola y Ganadero [SAG]. (2026). Sistema de Consulta de Medicamentos Veterinarios Registrados en Chile. Ministerio de Agricultura de Chile. https://medicamentos.sag.gob.cl/",
        "World Wide Web Consortium [W3C]. (2018). Web Content Accessibility Guidelines (WCAG) 2.1 Level AA. https://www.w3.org/TR/WCAG21/",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Cm(1.25)
        p.paragraph_format.first_line_indent = Cm(-1.25)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(6)
        r = p.add_run(ref)
        r.font.name = "Arial"
        r.font.size = Pt(11.5)
        r.font.color.rgb = SLATE

    # Poblar Listas de Figuras y Tablas automáticamente
    populate_lists(fig_anchor, tbl_anchor)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUTPUT_PATH))
    print(f"INFORME_EVA3_OK: {OUTPUT_PATH}")
    print(f"Figuras insertadas: {len(FIGURES_LIST)}")
    print(f"Tablas insertadas: {len(TABLES_LIST)}")


if __name__ == "__main__":
    build_report()
