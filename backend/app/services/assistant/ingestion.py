"""Reads text out of PDF / DOCX files and cuts it into chunks for the knowledge base.

Two steps:
1. extract_*(): file -> list of Blocks (a paragraph of text + its page number + the heading it sits under).
   - DOCX: headings come from Word's "Heading 1/2/3" styles; pages are counted from manual page breaks
     (a DOCX has no fixed pages, so without breaks everything is page 1).
   - PDF: text per page with pypdf; short heading-like lines start a new section. No OCR: a page without
     text (a scanned image) is skipped and recorded as a warning.
2. chunk_blocks(): "recursive" chunking — split by heading (section) -> by paragraph -> (by sentence if a
   paragraph is huge), then merge neighbours back together up to ~2000 characters (~500 tokens), with a
   ~200-character overlap so a sentence cut at a boundary still appears whole in one of the chunks.
"""
import re
from dataclasses import dataclass, field
from pathlib import Path

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from pypdf import PdfReader

MAX_CHARS = 2000      # ≈ 500 tokens (1 token ≈ 4 characters of English)
OVERLAP_CHARS = 200   # ≈ 50 tokens
MIN_PAGE_CHARS = 20   # a PDF page with less text than this counts as "no text"

_NUMBERED_HEADING = re.compile(r"^(\d+(\.\d+)*\.?|[A-Z]\.|Section \d+[:.]?)\s+\S")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
_BULLETS = ("- ", "• ", "* ", "– ")
# Page-number footers such as "3", "Page 3", "Page 3 of 9", "- 3 of 9 -" carry no meaning: skip them
_PAGE_NUMBER = re.compile(r"^[-–\s]*(page\s*)?\d+(\s*(of|/)\s*\d+)?[-–\s]*$", re.IGNORECASE)


@dataclass
class Block:
    page: int
    section: str
    text: str


@dataclass
class Extracted:
    blocks: list[Block]
    pages: int
    warnings: list[str] = field(default_factory=list)


@dataclass
class ChunkData:
    page: int
    section: str
    content: str


# ---------- 1. Extraction ----------
def extract(path: Path) -> Extracted:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return extract_pdf(path)
    if suffix == ".docx":
        return extract_docx(path)
    raise ValueError(f"Unsupported file type: {suffix}")


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _has_page_break(paragraph: Paragraph) -> bool:
    if paragraph.paragraph_format.page_break_before:
        return True
    xml = paragraph._p.xml  # raw Word XML of this paragraph
    return 'w:type="page"' in xml or "w:lastRenderedPageBreak" in xml


def _table_lines(table: Table) -> list[str]:
    """Each table row becomes one line: "cell | cell | cell" (merged cells repeat, so we dedupe)."""
    lines = []
    for row in table.rows:
        cells = dict.fromkeys(c for c in (_clean(cell.text) for cell in row.cells) if c)
        if cells:
            lines.append(" | ".join(cells))
    return lines


def _heading_level(paragraph: Paragraph) -> int:
    """1 for "Heading 1", 2 for "Heading 2"...; 0 for normal text; -1 for the document "Title"."""
    style = (paragraph.style.name if paragraph.style is not None else "") or ""
    if style == "Title":
        return -1
    if not style.startswith("Heading"):
        return 0
    last = style.split()[-1]
    return int(last) if last.isdigit() else 1


def extract_docx(path: Path) -> Extracted:
    document = Document(str(path))
    blocks: list[Block] = []
    page = 1
    headings: list[str] = []  # current heading path, e.g. ["What is covered", "Hospitalisation"]
    for item in document.iter_inner_content():  # paragraphs and tables, in document order
        section = " > ".join(headings)[:200]
        if isinstance(item, Table):
            blocks.extend(Block(page, section, line) for line in _table_lines(item))
            continue
        if _has_page_break(item) and blocks:
            page += 1
        text = _clean(item.text)
        level = _heading_level(item)
        if not text or level == -1:  # skip empty lines and the title (stored on the document instead)
            continue
        if level > 0:
            headings = headings[: level - 1] + [text]
        else:
            blocks.append(Block(page, section, text))
    return Extracted(blocks=blocks, pages=page)


def _looks_like_heading(line: str) -> bool:
    """Heuristic for PDFs (they have no heading styles): short line, no full stop at the end,
    and either numbered ("2.1 Waiting periods"), ALL CAPS, or Title Case."""
    if not 3 <= len(line) <= 80 or line.startswith(_BULLETS):  # a bullet point is never a heading
        return False
    if line.endswith((".", ",", ";", ":")) and not _NUMBERED_HEADING.match(line):
        return False
    if _NUMBERED_HEADING.match(line) or (line.isupper() and any(c.isalpha() for c in line)):
        return True
    words = re.findall(r"[A-Za-z][A-Za-z'-]*", line)
    small = {"and", "or", "of", "the", "a", "an", "for", "to", "in", "on", "is", "what", "not", "who"}
    return 1 <= len(words) <= 8 and all(w[0].isupper() or w.lower() in small for w in words)


def _pdf_page_blocks(raw: str, page: int, section: str) -> tuple[list[Block], str]:
    """Turns the text of one PDF page into paragraphs. A paragraph ends at a blank line, a heading or a new
    bullet point. Returns the blocks and the section that is still open at the end of the page."""
    blocks: list[Block] = []
    paragraph: list[str] = []

    def flush():
        if paragraph:
            blocks.append(Block(page, section, _clean(" ".join(paragraph))))
            paragraph.clear()

    for line in (raw_line.strip() for raw_line in raw.splitlines()):
        if _PAGE_NUMBER.match(line):
            continue
        if not line or line.startswith(_BULLETS) or _looks_like_heading(line):
            flush()
        if _looks_like_heading(line):
            section = line[:200]
        elif line:
            paragraph.append(line)
    flush()
    return blocks, section


def extract_pdf(path: Path) -> Extracted:
    reader = PdfReader(str(path))
    blocks: list[Block] = []
    warnings: list[str] = []
    section = ""  # a section can continue onto the next page
    for number, pdf_page in enumerate(reader.pages, start=1):
        raw = pdf_page.extract_text() or ""
        if len(raw.strip()) < MIN_PAGE_CHARS:
            warnings.append(f"Page {number} has no extractable text (scanned image?) - skipped")
            continue
        page_blocks, section = _pdf_page_blocks(raw, number, section)
        blocks.extend(page_blocks)
    if reader.pages and not blocks:
        warnings.append("No text found in this PDF (it may be scanned images; OCR is not supported)")
    return Extracted(blocks=blocks, pages=len(reader.pages), warnings=warnings)


# ---------- 2. Recursive chunking ----------
def _split_long(text: str) -> list[str]:
    """A paragraph longer than MAX_CHARS is split by sentences, and a giant sentence by words."""
    if len(text) <= MAX_CHARS:
        return [text]
    pieces, current = [], ""
    for sentence in _SENTENCE_END.split(text):
        while len(sentence) > MAX_CHARS:  # no sentence breaks at all: cut at a space
            cut = sentence.rfind(" ", 0, MAX_CHARS)
            cut = cut if cut > 0 else MAX_CHARS
            pieces.append(sentence[:cut])
            sentence = sentence[cut:].strip()
        if current and len(current) + 1 + len(sentence) > MAX_CHARS:
            pieces.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current:
        pieces.append(current)
    return pieces


def _tail(text: str) -> str:
    """Last ~OVERLAP_CHARS characters, starting at a word boundary."""
    if len(text) <= OVERLAP_CHARS:
        return text
    tail = text[-OVERLAP_CHARS:]
    space = tail.find(" ")
    return tail[space + 1:] if space != -1 else tail


def chunk_blocks(blocks: list[Block]) -> list[ChunkData]:
    chunks: list[ChunkData] = []
    # Level 1: group consecutive blocks by section (heading)
    groups: list[list[Block]] = []
    for block in blocks:
        if groups and groups[-1][0].section == block.section:
            groups[-1].append(block)
        else:
            groups.append([block])

    for group in groups:
        section = group[0].section
        # Level 2/3: paragraphs (split further if huge), each remembering its page
        pieces = [(b.page, piece) for b in group for piece in _split_long(b.text)]
        current, page = "", pieces[0][0]
        for piece_page, piece in pieces:
            if current and len(current) + 2 + len(piece) > MAX_CHARS:
                chunks.append(ChunkData(page, section, current))
                current, page = f"{_tail(current)}\n\n{piece}", piece_page  # overlap with previous chunk
            else:
                current = f"{current}\n\n{piece}" if current else piece
        if current:
            chunks.append(ChunkData(page, section, current))
    return chunks
