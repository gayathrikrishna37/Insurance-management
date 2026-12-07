"""Generates docs/ai-pipeline.svg: the AI pipelines (KYC, claim check, Policy Help) and where RAG comes in.

    cd InsuranceProj
    backend\.venv\Scripts\python docs\make_ai_diagram.py docs\ai-pipeline.svg

Then re-render the PNG (headless Edge screenshot at 1600 x 1760):
    msedge --headless --hide-scrollbars --window-size=1600,1760 --screenshot=<full path>\docs\ai-pipeline.png <file:/// URL of the SVG>
Edit the step texts below when an AI pipeline changes.
"""
import sys
from html import escape
from pathlib import Path

OUT = Path(sys.argv[1])
W = 1600
parts: list[str] = []
add = parts.append

KINDS = {  # fill, stripe, tag text, tag colour
    "client": ("#ffffff", "#b9ab95", "CLIENT", "#7d643c"),
    "ai": ("#fbf3e3", "#a8895a", "AI · gpt-4.1-mini (Azure)", "#7d643c"),
    "rag": ("#e6eef7", "#3f6e9e", "RAG SEARCH · Ollama embeddings + pgvector", "#2f5a85"),
    "py": ("#ffffff", "#26221f", "PYTHON RULES (no AI)", "#26221f"),
    "admin": ("#e8f2e8", "#4b7d4f", "ADMIN", "#3d6b41"),
    "store": ("#f1ece3", "#7d643c", "DATABASE", "#7d643c"),
}


def t(x, y, text, cls, anchor=None):
    a = f' text-anchor="{anchor}"' if anchor else ""
    add(f'<text x="{x}" y="{y}" class="{cls}"{a}>{escape(text)}</text>')


def box(x, y, w, kind, title, lines, step=None):
    """A step box; returns its height."""
    fill, stripe, tag, tagc = KINDS[kind]
    h = 62 + 19 * len(lines) + 6
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="#ddd5c8"/>')
    add(f'<rect x="{x}" y="{y}" width="7" height="{h}" rx="3" fill="{stripe}"/>')
    tx = x + 22
    if step is not None:
        add(f'<circle cx="{x + 33}" cy="{y + 40}" r="13" fill="{stripe}"/>')
        t(x + 33, y + 45, str(step), "num", "middle")
        tx = x + 56
    add(f'<text x="{x + 22}" y="{y + 20}" class="tag" fill="{tagc}" style="fill:{tagc}">{escape(tag)}</text>')
    t(tx, y + 46, title, "h3")
    for i, line in enumerate(lines):
        t(x + 22, y + 72 + 19 * i, line, "txt2")
    return h


def arrow(x, y1, y2, colour="#5c544c"):
    add(f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2 - 2}" stroke="{colour}" stroke-width="2" marker-end="url(#arrow)"/>')


def outcomes(x, y, w, items):
    """Three coloured result chips: (colour, line1, line2)."""
    cw = (w - 16) / len(items)
    for i, (col, l1, l2) in enumerate(items):
        cx = x + i * (cw + 8)
        add(f'<rect x="{cx}" y="{y}" width="{cw}" height="58" rx="9" fill="{col}"/>')
        t(cx + cw / 2, y + 24, l1, "chipW", "middle")
        t(cx + cw / 2, y + 44, l2, "chipW2", "middle")
    return 58


def column(x, y, w, header, sub, badge, badge_col, steps):
    t(x, y, header, "h2")
    t(x, y + 24, sub, "small")
    add(f'<rect x="{x}" y="{y + 38}" width="{w}" height="30" rx="15" fill="{badge_col}"/>')
    t(x + w / 2, y + 58, badge, "badge", "middle")
    cy = y + 88
    for i, s in enumerate(steps):
        if i:
            arrow(x + w / 2, cy, cy + 22)
            cy += 22
        if s[0] == "outcome":
            cy += outcomes(x, cy, w, s[1])
        else:
            kind, title, lines, *num = s
            cy += box(x, cy, w, kind, title, lines, num[0] if num else None)
    return cy


H = 1760
add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
    'font-family="Segoe UI, Arial, sans-serif">')
add("""<defs>
<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">
<path d="M0 0 L10 5 L0 10 z" fill="#5c544c"/></marker>
<style>
.title { font-family: Georgia, serif; font-size: 36px; font-weight: 700; fill: #ffffff; }
.subtitle { font-size: 17px; fill: #d6cdbf; }
.h2 { font-family: Georgia, serif; font-size: 23px; font-weight: 700; fill: #26221f; }
.h3 { font-size: 16.5px; font-weight: 700; fill: #26221f; }
.tag { font-size: 11.5px; font-weight: 700; letter-spacing: 1.3px; fill: #7d643c; }
.txt { font-size: 14px; fill: #3d3833; }
.txt2 { font-size: 13.5px; fill: #3d3833; }
.small { font-size: 13px; fill: #6b645c; }
.num { font-size: 14px; font-weight: 700; fill: #ffffff; }
.badge { font-size: 13.5px; font-weight: 700; fill: #ffffff; }
.chipW { font-size: 13.5px; font-weight: 700; fill: #ffffff; }
.chipW2 { font-size: 12.5px; fill: #ffffff; }
.th { font-size: 13px; font-weight: 700; letter-spacing: 1px; fill: #7d643c; }
.td { font-size: 14px; fill: #3d3833; }
.tdb { font-size: 14px; font-weight: 700; fill: #26221f; }
</style></defs>""")
add(f'<rect width="{W}" height="{H}" fill="#f4f1ec"/>')
add(f'<rect width="{W}" height="112" fill="#26221f"/><rect y="109" width="{W}" height="3" fill="#a8895a"/>')
t(40, 60, "AI pipelines — what the AI does, and where RAG comes in", "title")
t(42, 92, "Rule for every pipeline: the AI READS documents and JUDGES policy wording · Python CHECKS facts and DECIDES · "
          "an admin can override", "subtitle")

# ---------- Legend ----------
lx, ly = 40, 140
t(lx, ly + 5, "LEGEND", "tag")
legend = [("ai", "AI step: gpt-4.1-mini reads / judges"), ("rag", "RAG search: finds policy wording"),
          ("py", "Python rule: facts, no AI"), ("admin", "Admin: final say / override"),
          ("client", "Client action")]
x = lx + 80
for kind, label in legend:
    fill, stripe, *_ = KINDS[kind]
    add(f'<rect x="{x}" y="{ly - 10}" width="22" height="20" rx="4" fill="{fill}" stroke="{stripe}" stroke-width="2"/>')
    t(x + 30, ly + 5, label, "small")
    x += 30 + len(label) * 6.6 + 34

# ---------- Indexing (one time) ----------
iy = 185
add(f'<rect x="40" y="{iy}" width="1520" height="190" rx="14" fill="#ffffff" stroke="#ddd5c8"/>')
t(64, iy + 36, "Step 0 — Indexing: building the library RAG searches (done once per document, before any question)",
  "h2")
t(64, iy + 60, "RAG = Retrieval-Augmented Generation: first FIND the relevant policy text, then let the AI answer using "
               "only that text (with citations).", "small")
ix = [64, 364, 664, 964, 1264]
iw = 272
items = [
    ("admin", "Admin uploads", ["PDF / DOCX policy wording or guide", "Knowledge Base page (≤ size limit)"]),
    ("py", "Extract text", ["pypdf / python-docx (no OCR)", "pages without text are skipped"]),
    ("py", "Chunk", ["split at headings → paragraphs", "~2000 chars, ~200 overlap"]),
    ("rag", "Embed", ["Ollama nomic-embed-text:", "each chunk → 768 numbers"]),
    ("store", "Store", ["knowledge_chunks (pgvector", "HNSW index + keyword tsv index)"]),
]
for i, (kind, title, lines) in enumerate(items):
    fill, stripe, *_ = KINDS[kind]
    y0 = iy + 78
    add(f'<rect x="{ix[i]}" y="{y0}" width="{iw}" height="94" rx="10" fill="{fill}" stroke="{stripe}" stroke-width="1.5"/>')
    t(ix[i] + 16, y0 + 28, title, "h3")
    for j, line in enumerate(lines):
        t(ix[i] + 16, y0 + 52 + 19 * j, line, "txt2")
    if i < 4:
        add(f'<line x1="{ix[i] + iw + 2}" y1="{y0 + 47}" x2="{ix[i + 1] - 4}" y2="{y0 + 47}" stroke="#5c544c" '
            'stroke-width="2" marker-end="url(#arrow)"/>')

# ---------- Three pipelines ----------
cy0 = 430
cw = 490
xs = [40, 555, 1070]
RED, BLUE, GREEN = "#b04a3c", "#3f6e9e", "#4b7d4f"

end1 = column(xs[0], cy0, cw, "A · KYC check when buying", "Purchase service · purchase/kyc.py",
              "NO RAG — the AI only reads the ID", "#8a8178", [
                  ("client", "Upload ID proof (+ vehicle RC for Motor)",
                   ["POST /api/purchases/{id}/documents", "Purchase is PENDING_VERIFICATION"], 1),
                  ("ai", "AI READS the document",
                   ["photo → sent as an image · PDF → its text (pypdf)", "fills DocumentReading: type, name, DOB,",
                    "number, expiry, confidence — it does NOT decide", "scanned PDF without text → 'unreadable'"], 2),
                  ("py", "Python checks each fact",
                   ["right document type for the box", "name ≈ profile name", "number format + Aadhaar checksum",
                    "not expired · age from DOB = age quoted", "each check → pass / fail / unsure"], 3),
                  ("outcome", [(RED, "any FAIL", "KYC_REJECTED"), (BLUE, "any UNSURE", "MANUAL_REVIEW"),
                               (GREEN, "all PASS", "PENDING_PAYMENT")]),
                  ("admin", "Admin can override until paid",
                   ["/admin/verifications · approve or reject", "AI offline → MANUAL_REVIEW (never auto-reject)"], 4),
              ])

end2 = column(xs[1], cy0, cw, "B · Automatic claim check", "Claim service · claim/assessment.py + service.assess",
              "RAG USED ONCE — for the coverage question", BLUE, [
                  ("client", "File claim + upload documents",
                   ["type, who, date, amount, description", "one box per kind: bill · medical · report"], 1),
                  ("ai", "AI READS every document",
                   ["fills ClaimDocReading: kind, person, date,", "bill total, diagnosis/cause, looks edited?",
                    "saved on the document for the admin"], 2),
                  ("rag", "COVERAGE: is this covered by the plan?",
                   ["claim → situation text (ID numbers masked) →", "search THIS plan's", "wording + general guides (vector + keyword, RRF)",
                    "→ AI judges: covered / not covered / unclear", "→ Python: waiting period, dates on INCIDENT day"], 3),
                  ("py", "Python checks + payout",
                   ["same person · document dates · edited?", "duplicate · frequency · ₹1,00,000 auto limit",
                    "payout = min(claimed, bill total, cover left)"], 4),
                  ("outcome", [(RED, "any FAIL (fact)", "REJECTED"), (BLUE, "any UNSURE", "UNDER_REVIEW"),
                               (GREEN, "all PASS", "APPROVED by AI")]),
                  ("admin", "Admin decides / overrides until SETTLED",
                   ["/admin/claims shows checks, wording, readings", "AI offline → UNDER_REVIEW (never auto-reject)"], 5),
              ])

end3 = column(xs[2], cy0, cw, "C · Policy Help chat", "Assistant service · assistant/service.py",
              "FULL RAG — search, decide, explain", "#a8895a", [
                  ("client", "Client asks a question",
                   ["\"My mother has dengue, am I covered?\"", "+ up to 6 earlier messages",
                    "Python masks Aadhaar/PAN/card/mobile first"], 0),
                  ("ai", "Rewrite (only for follow-ups)",
                   ["\"what about my car?\" → full question"], 1),
                  ("rag", "Retrieve: find the wording",
                   ["question → 768 numbers (Ollama)", "vector top 20 + keyword top 20 → RRF merge",
                    "client's ACTIVE plans only: 3 chunks each", "+ 4 general chunks, numbered [1]..[n]"], 2),
                  ("ai", "Decide: one verdict per policy",
                   ["covered / not covered / unclear + reason", "cites chunk numbers only"], 3),
                  ("py", "Hard rules (Python wins)",
                   ["expired · waiting period · person not insured", "→ downgrade to not covered"], 4),
                  ("ai", "Explain: friendly answer",
                   ["written from the FINAL verdicts", "+ key points, next steps, sources"], 5),
                  ("py", "Guard + citations",
                   ["no \"Yes\" if nothing is covered", "sources mapped by Python (cannot be invented)"], 6),
              ])

# vertical separators
bottom = max(end1, end2, end3)
for sx in (547, 1062):
    add(f'<line x1="{sx}" y1="{cy0 - 20}" x2="{sx}" y2="{bottom}" stroke="#ddd5c8" stroke-width="1.5" '
        'stroke-dasharray="6 6"/>')

# link from claim coverage to the chat engine
add(f'<text x="{xs[1] + cw / 2}" y="{bottom + 28}" class="small" text-anchor="middle">B step 3 calls the same '
    'search + decide + hard rules as C (assistant_service.assess_claim_coverage), without the explain step</text>')

# ---------- Summary table ----------
ty = bottom + 70
add(f'<rect x="40" y="{ty}" width="1520" height="{H - ty - 40}" rx="14" fill="#ffffff" stroke="#ddd5c8"/>')
t(64, ty + 38, "Where does each model come in?", "h2")
cols = [64, 330, 640, 960, 1260]
heads = ["PIPELINE", "AI READS DOCUMENTS?", "RAG (SEARCH POLICY TEXT)?", "WHO DECIDES?", "IF AI IS OFFLINE"]
for c, hd in zip(cols, heads):
    t(c, ty + 74, hd, "th")
add(f'<line x1="64" y1="{ty + 86}" x2="1536" y2="{ty + 86}" stroke="#e6e0d6" stroke-width="1.5"/>')
rows = [
    ("A · KYC (buying)", "Yes — ID / RC", "No", "Python (admin overrides)", "→ admin review"),
    ("B · Claim check", "Yes — bills, reports", "Yes — coverage step", "Python (admin overrides)", "→ admin review"),
    ("C · Policy Help chat", "No", "Yes — every answer", "AI + Python hard rules", "HTTP 503, rest of app works"),
]
for r, row in enumerate(rows):
    yy = ty + 114 + r * 34
    for i, (c, cell) in enumerate(zip(cols, row)):
        t(c, yy, cell, "tdb" if i == 0 else "td")
yy = ty + 114 + 3 * 34 + 6
t(64, yy, "gpt-4.1-mini (Azure) = reading + judging + writing · nomic-embed-text (Ollama, local) = turning text into "
          "numbers for search only · app/core/llm.py is the ONLY file that calls either model.", "small")
add("</svg>")
OUT.write_text("\n".join(parts), encoding="utf-8")
print("bottom", bottom, "table top", ty)
