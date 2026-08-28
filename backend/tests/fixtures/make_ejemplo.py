"""Genera tests/fixtures/ejemplo.docx (fixture real del parser docx, spec §10).

Regenerar: `uv run python tests/fixtures/make_ejemplo.py`
Contiene el núcleo con ida y vuelta: H1-H3, párrafos, listas y negrita/cursiva,
más una tabla (soportada pero fuera del assert estricto de round-trip).
"""

from pathlib import Path
from typing import Any

from docx import Document


def build() -> Any:
    doc: Any = Document()
    doc.add_heading("Rangos de apertura", level=1)

    doc.add_heading("Introducción", level=2)
    p = doc.add_paragraph("El open-raise estándar es de ")
    p.add_run("2.5bb").bold = True
    p.add_run(" salvo en ")
    p.add_run("posiciones tempranas").italic = True
    p.add_run(".")

    doc.add_heading("Por posición", level=3)
    doc.add_paragraph("UTG: rango tight.", style="List Bullet")
    doc.add_paragraph("BTN: rango amplio.", style="List Bullet")

    doc.add_paragraph("Ajustar contra 3-bets:", style="List Number")
    doc.add_paragraph("Foldear los bloqueadores flojos.", style="List Number")

    table = doc.add_table(rows=2, cols=2)
    table.style = "Table Grid"
    table.rows[0].cells[0].text = "Posición"
    table.rows[0].cells[1].text = "Rango"
    table.rows[1].cells[0].text = "BTN"
    table.rows[1].cells[1].text = "45%"

    return doc


if __name__ == "__main__":
    out = Path(__file__).parent / "ejemplo.docx"
    build().save(out)
    print(f"Escrito {out}")
