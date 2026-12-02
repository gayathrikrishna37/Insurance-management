"""A tiny PDF writer in plain Python (no extra library), used only to create the demo knowledge PDFs.

A PDF is a text file with numbered "objects": a catalog -> a list of pages -> each page has a "content stream"
of drawing commands such as  BT /F1 11 Tf (Hello) Tj ET  ("begin text, font 1 size 11, show 'Hello', end text").
We use the two fonts every PDF reader has built in (Helvetica and Helvetica-Bold), so nothing is embedded.

Usage:
    pdf = SimplePdf("Glossary of Insurance Terms")
    pdf.heading("1. Sum insured")
    pdf.paragraph("The maximum amount the policy pays in a policy year.")
    pdf.bullets(["First point.", "Second point."])
    pdf.save("glossary.pdf")
Headings should be numbered ("2. Waiting periods") so the PDF reader in ingestion.py recognises them as sections.
"""
from pathlib import Path

PAGE_W, PAGE_H = 595, 842  # A4 in points (1 point = 1/72 inch)
MARGIN = 56
LEADING = 15               # distance between lines
BODY, HEAD, TITLE = 10.5, 13, 17

# Rough Helvetica character widths (in 1/1000 of the font size) - good enough for wrapping lines
_NARROW, _WIDE = set("il.,;:'|!()[]ftjr "), set("mwMW@%")


def _char_width(c: str) -> float:
    if c in _NARROW:
        return 280
    if c in _WIDE:
        return 850
    if c.isupper():
        return 680
    if c.isdigit():
        return 556
    return 520


def _to_latin1(text: str) -> str:
    """The built-in fonts only know Latin-1 characters: replace the few others we use."""
    for a, b in {"₹": "Rs. ", "–": "-", "—": "-", "‘": "'", "’": "'", "“": '"', "”": '"', "•": "-", "…": "..."}.items():
        text = text.replace(a, b)
    return text.encode("latin-1", "replace").decode("latin-1")


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


class SimplePdf:
    def __init__(self, title: str):
        self.pages: list[list[str]] = []  # each page = list of drawing commands
        self._new_page()
        self._line(title, "F2", TITLE)
        self._blank()

    # ----- page handling -----
    def _new_page(self) -> None:
        self.pages.append([])
        self.y = PAGE_H - MARGIN

    def _room(self, lines: int) -> None:
        if self.y - lines * LEADING < MARGIN + 20:
            self._new_page()

    def _line(self, text: str, font: str = "F1", size: float = BODY, indent: float = 0) -> None:
        self._room(1)
        self.pages[-1].append(f"BT /{font} {size} Tf {MARGIN + indent} {self.y:.1f} Td ({_escape(_to_latin1(text))}) Tj ET")
        self.y -= LEADING

    def _blank(self) -> None:
        # An empty text line: the PDF reader then sees a blank line = paragraph break
        self.pages[-1].append(f"BT /F1 {BODY} Tf {MARGIN} {self.y:.1f} Td () Tj ET")
        self.y -= LEADING * 0.6

    def _wrap(self, text: str, size: float, width: float) -> list[str]:
        lines, current, used = [], "", 0.0
        for word in _to_latin1(text).split():
            w = sum(_char_width(c) for c in word + " ") * size / 1000
            if current and used + w > width:
                lines.append(current)
                current, used = word, w
            else:
                current, used = f"{current} {word}".strip(), used + w
        if current:
            lines.append(current)
        return lines

    # ----- public API -----
    def heading(self, text: str) -> None:
        self._room(3)  # never leave a heading alone at the bottom of a page
        self._line(text, "F2", HEAD)

    def paragraph(self, text: str) -> None:
        lines = self._wrap(text, BODY, PAGE_W - 2 * MARGIN)
        for line in lines:
            self._line(line)
        self._blank()

    def bullets(self, items: list[str]) -> None:
        for item in items:
            lines = self._wrap(item, BODY, PAGE_W - 2 * MARGIN - 14)
            for i, line in enumerate(lines):
                self._line(("- " if i == 0 else "  ") + line, indent=0 if i == 0 else 4)
            self._blank()

    def save(self, path: str | Path) -> None:
        objects = ["<< /Type /Catalog /Pages 2 0 R >>", None,  # pages list is filled in below
                   "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
                   "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"]
        page_ids = []
        total = len(self.pages)
        for number, commands in enumerate(self.pages, start=1):
            footer = f"BT /F1 8 Tf {PAGE_W / 2 - 12} 30 Td (- {number} of {total} -) Tj ET"
            stream = "\n".join(commands + [footer])
            objects.append(f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream")
            content_id = len(objects)
            objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_W} {PAGE_H}] "
                           f"/Contents {content_id} 0 R /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> >>")
            page_ids.append(len(objects))
        objects[1] = f"<< /Type /Pages /Kids [{' '.join(f'{i} 0 R' for i in page_ids)}] /Count {total} >>"

        out, offsets = b"%PDF-1.4\n", []
        for i, obj in enumerate(objects, start=1):
            offsets.append(len(out))
            out += f"{i} 0 obj\n{obj}\nendobj\n".encode("latin-1")
        xref = len(out)
        out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
        out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
        out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
        Path(path).write_bytes(out)
