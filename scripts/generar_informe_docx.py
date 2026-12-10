"""Convierte informe/Informe_Agente_ASI.md en un DOCX con portada y estilo.

Uso:
    python scripts/generar_informe_docx.py
"""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

RAIZ = Path(__file__).resolve().parents[1]
ORIGEN = RAIZ / "informe" / "Informe_Agente_ASI.md"
DESTINO = RAIZ / "informe" / "Informe_Agente_ASI.docx"

AZUL = RGBColor(0x1F, 0x3B, 0x63)
GRIS = RGBColor(0x44, 0x44, 0x44)
CODIGO_FONDO = "F2F2F2"


def _sombra(parrafo, color: str) -> None:
    pPr = parrafo._p.get_or_add_pPr()  # noqa: SLF001
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    pPr.append(shd)


def _borde_inferior(parrafo, color: str = "1F3B63", tam: int = 8) -> None:
    pPr = parrafo._p.get_or_add_pPr()  # noqa: SLF001
    bordes = OxmlElement("w:pBdr")
    borde = OxmlElement("w:bottom")
    borde.set(qn("w:val"), "single")
    borde.set(qn("w:sz"), str(tam))
    borde.set(qn("w:space"), "4")
    borde.set(qn("w:color"), color)
    bordes.append(borde)
    pPr.append(bordes)


def _numeracion_pagina(parrafo) -> None:
    run = parrafo.add_run()
    inicio = OxmlElement("w:fldChar")
    inicio.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fin = OxmlElement("w:fldChar")
    fin.set(qn("w:fldCharType"), "end")
    run._r.append(inicio)  # noqa: SLF001
    run._r.append(instr)  # noqa: SLF001
    run._r.append(fin)  # noqa: SLF001


def _texto_con_formato(parrafo, texto: str, tam: float = 11, color=None) -> None:
    """Aplica **negrita**, `código` y *cursiva* dentro de un párrafo."""
    piezas = re.split(r"(\*\*.+?\*\*|`[^`]+`|\*[^*]+\*)", texto)
    for pieza in piezas:
        if not pieza:
            continue
        if pieza.startswith("**") and pieza.endswith("**") and len(pieza) > 4:
            run = parrafo.add_run(pieza[2:-2])
            run.bold = True
        elif pieza.startswith("`") and pieza.endswith("`") and len(pieza) > 2:
            run = parrafo.add_run(pieza[1:-1])
            run.font.name = "Consolas"
            run.font.size = Pt(tam - 1)
            run.font.color.rgb = RGBColor(0x8B, 0x1A, 0x1A)
        elif pieza.startswith("*") and pieza.endswith("*") and len(pieza) > 2:
            run = parrafo.add_run(pieza[1:-1])
            run.italic = True
        else:
            run = parrafo.add_run(pieza)
        run.font.size = Pt(tam)
        if color is not None:
            run.font.color.rgb = color


def _propiedad_fila(fila, etiqueta: str) -> None:
    trPr = fila._tr.get_or_add_trPr()  # noqa: SLF001
    elemento = OxmlElement(f"w:{etiqueta}")
    trPr.append(elemento)


def _anchos(filas: list[list[str]], columnas: int, disponible_cm: float) -> list[float]:
    pesos = []
    for j in range(columnas):
        largo = max(len(f[j]) for f in filas if j < len(f))
        pesos.append(max(7, min(largo, 70)))
    total = sum(pesos)
    anchos = [disponible_cm * p / total for p in pesos]
    minimo = 2.0
    while any(a < minimo for a in anchos):
        faltan = sum(minimo - a for a in anchos if a < minimo)
        sobrante = sum(a - minimo for a in anchos if a > minimo)
        anchos = [
            minimo if a < minimo else a - faltan * (a - minimo) / sobrante
            for a in anchos
        ]
    return anchos


def _tabla(documento, filas: list[list[str]]) -> None:
    if len(filas) < 2:
        return
    columnas = max(len(f) for f in filas)
    tabla = documento.add_table(rows=0, cols=columnas)
    tabla.style = "Table Grid"
    tabla.alignment = WD_TABLE_ALIGNMENT.CENTER
    tabla.autofit = False
    anchos = _anchos(filas, columnas, 16.0)
    for i, fila in enumerate(filas):
        fila_doc = tabla.add_row()
        _propiedad_fila(fila_doc, "cantSplit")
        if i == 0:
            _propiedad_fila(fila_doc, "tblHeader")
        for j in range(columnas):
            texto = fila[j] if j < len(fila) else ""
            celda = fila_doc.cells[j]
            celda.width = Cm(anchos[j])
            celda.text = ""
            parrafo = celda.paragraphs[0]
            parrafo.alignment = WD_ALIGN_PARAGRAPH.LEFT
            parrafo.paragraph_format.space_before = Pt(1)
            parrafo.paragraph_format.space_after = Pt(1)
            _texto_con_formato(parrafo, texto, tam=8.5)
            if i == 0:
                for run in parrafo.runs:
                    run.bold = True
                    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                _sombra(parrafo, "1F3B63")
    for j in range(columnas):
        tabla.columns[j].width = Cm(anchos[j])
    documento.add_paragraph()


def _bloque_codigo(documento, lineas: list[str]) -> None:
    for indice, linea in enumerate(lineas):
        parrafo = documento.add_paragraph()
        parrafo.paragraph_format.space_before = Pt(0)
        parrafo.paragraph_format.space_after = Pt(0)
        parrafo.paragraph_format.left_indent = Cm(0.6)
        parrafo.paragraph_format.keep_together = True
        parrafo.paragraph_format.keep_with_next = indice < len(lineas) - 1
        run = parrafo.add_run(linea if linea else " ")
        run.font.name = "Consolas"
        run.font.size = Pt(8.5)
        _sombra(parrafo, CODIGO_FONDO)
    documento.add_paragraph()


def _unir_lineas(lineas: list[str]) -> list[str]:
    """Une líneas de un mismo párrafo o viñeta antes de convertirlas."""
    salida: list[str] = []
    buffer: list[str] = []
    en_codigo = False

    def volcar() -> None:
        if buffer:
            salida.append(" ".join(buffer).strip())
            buffer.clear()

    for linea in lineas:
        limpia = linea.strip()
        if limpia.startswith("```"):
            volcar()
            en_codigo = not en_codigo
            salida.append(linea)
            continue
        if en_codigo:
            salida.append(linea)
            continue
        if not limpia:
            volcar()
            salida.append("")
            continue
        if re.match(r"^(#{1,6}\s|\||>|---+$)", limpia):
            volcar()
            salida.append(linea)
            continue
        if re.match(r"^([-*]|\d+\.)\s+", limpia):
            volcar()
            buffer.append(limpia)
            continue
        buffer.append(limpia)
    volcar()
    return salida


def _portada(documento) -> None:
    for _ in range(2):
        documento.add_paragraph()

    p = documento.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("UNIVERSIDAD NACIONAL DE COLOMBIA")
    run.bold = True
    run.font.size = Pt(16)
    run.font.color.rgb = AZUL
    p2 = documento.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p2.add_run("Sede Manizales · Facultad de Administración")
    run.font.size = Pt(12)
    run.font.color.rgb = GRIS
    p3 = documento.add_paragraph()
    p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p3.add_run("Departamento de Informática y Computación")
    run.font.size = Pt(11)
    run.font.color.rgb = GRIS

    for _ in range(3):
        documento.add_paragraph()

    p = documento.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Agente ASI")
    run.bold = True
    run.font.size = Pt(30)
    run.font.color.rgb = AZUL

    p = documento.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(
        "RAG + Sistema Experto + IA Generativa\npara reglamentos académicos"
    )
    run.font.size = Pt(16)
    run.font.color.rgb = RGBColor(0x2E, 0x5A, 0x88)

    p = documento.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Proyecto final — Opción 9")
    run.bold = True
    run.font.size = Pt(13)
    run.font.color.rgb = GRIS

    for _ in range(4):
        documento.add_paragraph()

    datos = [
        ("Curso", "Sistemas Inteligentes Computacionales"),
        ("Profesor", "Néstor Darío Duque Méndez"),
        ("Autores", "Manuela Gama Peña · Franklin Alfonso Libreros"),
        ("Programa", "Administración de Sistemas Informáticos"),
        ("Año", "2026"),
    ]
    for etiqueta, valor in datos:
        p = documento.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run(f"{etiqueta}: ")
        run.bold = True
        run.font.size = Pt(11)
        run = p.add_run(valor)
        run.font.size = Pt(11)

    documento.add_page_break()


def convertir() -> Path:
    lineas = _unir_lineas(ORIGEN.read_text(encoding="utf-8").splitlines())
    documento = Document()

    seccion = documento.sections[0]
    seccion.page_height = Cm(29.7)
    seccion.page_width = Cm(21.0)
    seccion.top_margin = Cm(2.3)
    seccion.bottom_margin = Cm(2.3)
    seccion.left_margin = Cm(2.4)
    seccion.right_margin = Cm(2.4)

    normal = documento.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.12

    pie = seccion.footer.paragraphs[0]
    pie.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pie_run = pie.add_run("Informe final · Agente ASI · UNAL Manizales · ")
    pie_run.font.size = Pt(8)
    pie_run.font.color.rgb = GRIS
    _numeracion_pagina(pie)
    for run in pie.runs:
        run.font.size = Pt(8)
        run.font.color.rgb = GRIS

    _portada(documento)

    i = 0
    omitir_primer_h1 = True
    while i < len(lineas):
        linea = lineas[i]
        limpia = linea.strip()

        if not limpia:
            i += 1
            continue

        if limpia.startswith("```"):
            bloque: list[str] = []
            i += 1
            while i < len(lineas) and not lineas[i].strip().startswith("```"):
                bloque.append(lineas[i].rstrip())
                i += 1
            i += 1
            _bloque_codigo(documento, bloque)
            continue

        if re.fullmatch(r"-{3,}", limpia):
            parrafo = documento.add_paragraph()
            parrafo.paragraph_format.space_before = Pt(2)
            parrafo.paragraph_format.space_after = Pt(2)
            _borde_inferior(parrafo, "BFBFBF", 6)
            i += 1
            continue

        if limpia.startswith("|"):
            filas: list[list[str]] = []
            while i < len(lineas) and lineas[i].strip().startswith("|"):
                cruda = lineas[i].strip().strip("|")
                if not re.fullmatch(r"[\s:|-]+", cruda):
                    filas.append([c.strip() for c in cruda.split("|")])
                i += 1
            _tabla(documento, filas)
            continue

        if limpia.startswith("#"):
            nivel = len(limpia) - len(limpia.lstrip("#"))
            texto = limpia[nivel:].strip()
            texto = re.sub(r"\*\*(.+?)\*\*", r"\1", texto).replace("`", "")
            i += 1
            if nivel == 1 and omitir_primer_h1:
                omitir_primer_h1 = False
                continue
            parrafo = documento.add_paragraph()
            parrafo.paragraph_format.space_before = Pt(16 if nivel <= 2 else 10)
            parrafo.paragraph_format.space_after = Pt(4)
            parrafo.paragraph_format.keep_with_next = True
            run = parrafo.add_run(texto)
            run.bold = True
            run.font.color.rgb = AZUL
            run.font.size = Pt(19 if nivel == 1 else 14 if nivel == 2 else 12)
            if nivel == 2:
                _borde_inferior(parrafo)
            continue

        if limpia.startswith(">"):
            parrafo = documento.add_paragraph()
            parrafo.paragraph_format.left_indent = Cm(0.8)
            parrafo.paragraph_format.space_before = Pt(4)
            parrafo.paragraph_format.space_after = Pt(8)
            _texto_con_formato(parrafo, limpia.lstrip("> ").strip(), tam=10, color=GRIS)
            for run in parrafo.runs:
                run.italic = True
            i += 1
            continue

        if re.match(r"^[-*]\s+", limpia):
            parrafo = documento.add_paragraph(style="List Bullet")
            parrafo.paragraph_format.space_after = Pt(2)
            _texto_con_formato(parrafo, re.sub(r"^[-*]\s+", "", limpia))
            i += 1
            continue

        if re.match(r"^\d+\.\s+", limpia):
            parrafo = documento.add_paragraph()
            parrafo.paragraph_format.left_indent = Cm(0.75)
            parrafo.paragraph_format.first_line_indent = Cm(-0.5)
            parrafo.paragraph_format.space_after = Pt(2)
            _texto_con_formato(parrafo, limpia)
            i += 1
            continue

        parrafo = documento.add_paragraph()
        parrafo.alignment = WD_ALIGN_PARAGRAPH.LEFT
        _texto_con_formato(parrafo, limpia)
        i += 1

    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    documento.save(DESTINO)
    return DESTINO


if __name__ == "__main__":
    print(convertir())
