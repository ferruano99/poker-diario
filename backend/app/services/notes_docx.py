"""Conversión Word (.docx) ↔ markdown para el módulo Apuntes (spec §7).

Núcleo soportado con ida y vuelta garantizada: títulos H1-H3, párrafos,
listas (viñeta/numerada) y negrita/cursiva. Las tablas se soportan en ambos
sentidos pero quedan fuera del assert estricto de round-trip. Las imágenes se
ignoran (se avisa).
"""

from __future__ import annotations

import io
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

from docx import Document
from docx.document import Document as _DocxDocument
from docx.oxml.ns import qn
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table
from docx.text.paragraph import Paragraph

MAX_DOCX_BYTES = 10 * 1024 * 1024  # 10 MB (spec §7)

_NUM_LINE = re.compile(r"^(\d+)\.\s+(.*)$")
_BULLET_LINE = re.compile(r"^[-*]\s+(.*)$")
_INLINE = re.compile(r"(\*\*\*.+?\*\*\*|\*\*.+?\*\*|\*.+?\*)")


@dataclass
class ParsedNote:
    titulo: str
    contenido_md: str
    tags: list[str] = field(default_factory=list)


# ── docx → markdown (importación) ────────────────────────────────────────────


def _iter_blocks(doc: _DocxDocument) -> Iterator[Paragraph | Table]:
    """Párrafos y tablas del cuerpo, en orden de aparición."""
    body = doc.element.body
    for child in body.iterchildren():
        if isinstance(child, CT_P):
            yield Paragraph(child, doc)
        elif isinstance(child, CT_Tbl):
            yield Table(child, doc)


def _runs_to_md(para: Paragraph) -> str:
    """Texto del párrafo con negrita/cursiva a markdown, fusionando runs contiguos."""
    segments: list[tuple[str, bool, bool]] = []
    for run in para.runs:
        text = run.text
        if not text:
            continue
        bold = bool(run.bold)
        italic = bool(run.italic)
        if segments and segments[-1][1] == bold and segments[-1][2] == italic:
            prev, _, _ = segments[-1]
            segments[-1] = (prev + text, bold, italic)
        else:
            segments.append((text, bold, italic))
    out: list[str] = []
    for text, bold, italic in segments:
        if bold and italic:
            out.append(f"***{text}***")
        elif bold:
            out.append(f"**{text}**")
        elif italic:
            out.append(f"*{text}*")
        else:
            out.append(text)
    return "".join(out)


def _table_to_md(table: Table) -> list[str]:
    rows = [[cell.text.strip() for cell in row.cells] for row in table.rows]
    if not rows:
        return []
    ncols = len(rows[0])
    lines = ["| " + " | ".join(rows[0]) + " |", "| " + " | ".join(["---"] * ncols) + " |"]
    for row in rows[1:]:
        lines.append("| " + " | ".join(row) + " |")
    return lines


def _blocks_to_md(blocks: list[Paragraph | Table]) -> str:
    lines: list[str] = []
    num_counter = 0
    for block in blocks:
        if isinstance(block, Table):
            num_counter = 0
            if lines and lines[-1] != "":
                lines.append("")
            lines.extend(_table_to_md(block))
            lines.append("")
            continue

        style = (block.style.name or "").strip() if block.style else ""
        if style == "List Number":
            num_counter += 1
            lines.append(f"{num_counter}. {_runs_to_md(block)}")
            continue
        num_counter = 0
        if style == "Heading 1":
            _blank_before(lines)
            lines.append(f"# {block.text}")
        elif style == "Heading 2":
            _blank_before(lines)
            lines.append(f"## {block.text}")
        elif style == "Heading 3":
            _blank_before(lines)
            lines.append(f"### {block.text}")
        elif style == "List Bullet":
            lines.append(f"- {_runs_to_md(block)}")
        else:
            text = _runs_to_md(block)
            if text.strip():
                _blank_before(lines)
                lines.append(text)
    return "\n".join(lines).strip("\n")


def _blank_before(lines: list[str]) -> None:
    if lines and lines[-1] != "":
        lines.append("")


def parse_docx(data: bytes, *, fallback_title: str) -> tuple[list[ParsedNote], list[str]]:
    """Convierte un .docx en apuntes propuestos + avisos (spec §7).

    - Varios H1 → un apunte por H1 (título = texto del H1).
    - Un único H1 → título del documento (un solo apunte).
    - Sin H1 → un apunte con `fallback_title`.
    """
    doc = Document(io.BytesIO(data))
    blocks = list(_iter_blocks(doc))
    warnings: list[str] = []
    if doc.inline_shapes and len(doc.inline_shapes) > 0:
        warnings.append("Las imágenes no se importan (fuera del MVP); se han ignorado.")

    h1_positions = [
        i
        for i, b in enumerate(blocks)
        if isinstance(b, Paragraph) and b.style and (b.style.name or "").strip() == "Heading 1"
    ]

    notes: list[ParsedNote] = []
    if len(h1_positions) >= 2:
        for j, start in enumerate(h1_positions):
            end = h1_positions[j + 1] if j + 1 < len(h1_positions) else len(blocks)
            title = _heading_text(blocks[start])
            notes.append(ParsedNote(title, _blocks_to_md(blocks[start + 1 : end])))
    elif len(h1_positions) == 1:
        start = h1_positions[0]
        title = _heading_text(blocks[start])
        body_blocks = blocks[:start] + blocks[start + 1 :]
        notes.append(ParsedNote(title, _blocks_to_md(body_blocks)))
    else:
        notes.append(ParsedNote(fallback_title, _blocks_to_md(blocks)))

    return notes, warnings


def _heading_text(block: Paragraph | Table) -> str:
    text = block.text.strip() if isinstance(block, Paragraph) else ""
    return text or "Sin título"


# ── markdown → docx (exportación) ────────────────────────────────────────────


def _add_inline_runs(paragraph: Any, text: str) -> None:
    for chunk in _INLINE.split(text):
        if not chunk:
            continue
        if chunk.startswith("***") and chunk.endswith("***"):
            run = paragraph.add_run(chunk[3:-3])
            run.bold = True
            run.italic = True
        elif chunk.startswith("**") and chunk.endswith("**"):
            paragraph.add_run(chunk[2:-2]).bold = True
        elif chunk.startswith("*") and chunk.endswith("*"):
            paragraph.add_run(chunk[1:-1]).italic = True
        else:
            paragraph.add_run(chunk)


def _md_table_rows(lines: list[str]) -> list[list[str]]:
    rows: list[list[str]] = []
    for line in lines:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(set(c) <= {"-", ":"} and c for c in cells):
            continue  # fila separadora | --- |
        rows.append(cells)
    return rows


def _append_note_body(doc: Any, contenido_md: str) -> None:
    lines = contenido_md.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        if stripped.startswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i])
                i += 1
            _append_table(doc, table_lines)
            continue
        if stripped.startswith("### "):
            doc.add_heading(stripped[4:], level=3)
        elif stripped.startswith("## "):
            doc.add_heading(stripped[3:], level=2)
        elif stripped.startswith("# "):
            doc.add_heading(stripped[2:], level=1)
        elif _NUM_LINE.match(stripped):
            para = doc.add_paragraph(style="List Number")
            _add_inline_runs(para, _NUM_LINE.match(stripped).group(2))  # type: ignore[union-attr]
        elif _BULLET_LINE.match(stripped):
            para = doc.add_paragraph(style="List Bullet")
            _add_inline_runs(para, _BULLET_LINE.match(stripped).group(1))  # type: ignore[union-attr]
        else:
            _add_inline_runs(doc.add_paragraph(), stripped)
        i += 1


def _append_table(doc: Any, table_lines: list[str]) -> None:
    rows = _md_table_rows(table_lines)
    if not rows:
        return
    ncols = max(len(r) for r in rows)
    table = doc.add_table(rows=len(rows), cols=ncols)
    table.style = "Table Grid"
    for r, cells in enumerate(rows):
        for c in range(ncols):
            table.rows[r].cells[c].text = cells[c] if c < len(cells) else ""


def _add_toc(doc: Any) -> None:
    """Inserta un campo TOC que Word rellena al abrir el documento."""
    paragraph = doc.add_paragraph()
    run = paragraph.add_run()
    fld_begin = _oxml("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = _oxml("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = 'TOC \\o "1-3" \\h \\z \\u'
    fld_sep = _oxml("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = _oxml("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    for el in (fld_begin, instr, fld_sep, fld_end):
        run._r.append(el)


def _oxml(tag: str) -> Any:
    from docx.oxml import OxmlElement

    return OxmlElement(tag)


def note_to_docx(titulo: str, contenido_md: str) -> bytes:
    """Un apunte → .docx (título como Heading 1, cuerpo convertido)."""
    doc: Any = Document()
    doc.add_heading(titulo, level=1)
    _append_note_body(doc, contenido_md)
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def notes_to_docx(notes: list[tuple[str, str]], *, with_toc: bool = True) -> bytes:
    """Varios apuntes → un único .docx compilado, cada uno bajo su Heading 1 + TOC."""
    doc: Any = Document()
    if with_toc and notes:
        doc.add_heading("Índice", level=1)
        _add_toc(doc)
        doc.add_page_break()
    for titulo, contenido_md in notes:
        doc.add_heading(titulo, level=1)
        _append_note_body(doc, contenido_md)
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()
