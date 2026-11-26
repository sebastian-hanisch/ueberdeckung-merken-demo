"""PDF-Bericht zu Experiment 1 (fpdf2, Kernschrift Helvetica): Aufgabe, Verdikt und die Ankünfte der Suche als Tabelle.
Wird erst auf Klick erzeugt."""

from __future__ import annotations

from fpdf import FPDF

# Zeichen außerhalb von Latin-1, die die Kernschriften nicht können
REPLACEMENTS = {"„": '"', "“": '"', "”": '"', "–": "-", "—": "-", "…": "...", "→": "->", "✓": "ja", "⊥": "leer", "⊤": "fertig",
                "€": "EUR"}
WIDTHS = (14, 74, 34, 68)
HEADERS = ("Schritt", "belegte Felder", "Ankunft", "gesetzte Optionen")


def latin1(text: str) -> str:
    for old, new in REPLACEMENTS.items():
        text = text.replace(old, new)
    return text.encode("latin-1", "replace").decode("latin-1")


def build_pdf(title: str, task: str, verdict: str, rows: list[tuple[str, str, str, str]]) -> bytes:
    """`rows`: (Schritt, belegte Felder, Art der Ankunft, gesetzte Optionen)."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.multi_cell(0, 8, latin1(title), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.multi_cell(0, 6, latin1(f"Aufgabe: {task}"), new_x="LMARGIN", new_y="NEXT")
    pdf.multi_cell(0, 6, latin1(verdict.replace("**", "")), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 9)
    for width, header in zip(WIDTHS, HEADERS):
        pdf.cell(width, 6, latin1(header), border=1)
    pdf.ln()
    pdf.set_font("Helvetica", "", 8)
    for row in rows:
        for width, value in zip(WIDTHS, row):
            text = latin1(value)
            while pdf.get_string_width(text) > width - 2:
                text = text[:-4] + "..."
            pdf.cell(width, 5, text, border=1)
        pdf.ln()
    return bytes(pdf.output())
