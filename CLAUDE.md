# Insurance Management System — Project Instructions

These instructions apply to all work in this repository. Read them before making any change.

## About the developer

The developer is a **beginner**. Always:
- Explain every new folder and file you create, and why it exists.
- Explain technical concepts in plain, beginner-friendly language.
- Work in small steps; test after each step and fix errors before moving on.
- Inspect existing files before editing. **Never overwrite existing code without reading it first.**
- Prefer a working local MVP over extra features. Avoid unnecessary complexity.

## Current architecture (local MVP)

```
React app (Vite, :5173)  ──REST + JWT──▶  ONE FastAPI app (:8000)  ──▶  ONE PostgreSQL DB (:5433, + pgvector)
  client module + admin module             seven service modules         insurance_db
                                                 │ assistant only
                                                 ├──▶ Ollama (:11434)  nomic-embed-text embeddings
                                                 └──▶ Azure AI Foundry gpt-4.1-mini (chat, structured output)
```

Full diagram: `docs/architecture.svg` (+ `architecture.png`). **Update it when services, tables, pages or the AI
pipeline change** (re-render the PNG, e.g. headless Edge screenshot of the SVG at 1600×2150).

- **Frontend:** ONE React application with two modules (`client/`, `admin/`) sharing one `package.json`,
  one router, and shared components. Role-based routing picks the module after login.
- **Backend:** ONE FastAPI application containing **seven logically separate services**.
- **Database:** ONE PostgreSQL database (`insurance_db`). Missing tables are created on startup. There is no
  migration tool yet: after changing a model's columns, run `python seed.py --reset` (deletes all demo data).
- **Payments are simulated** — no real payment gateway. Test card ending `0002` is declined on purpose.
- **Public website** (home, plans, compare) is visible without login; buying requires a client login.
- Docker / production deployment is **out of scope for now**.

## Technology stack

| Layer          | Technology |
|----------------|------------|
| Frontend       | React 18 + Vite, React Router v6, Axios, Recharts (charts), jsPDF (PDF certificates/receipts) |
| Backend        | Python 3, FastAPI, SQLAlchemy 2, Pydantic v2, python-multipart (file uploads) |
| Database       | PostgreSQL 16 (local demo server on port 5433) + pgvector extension |
| AI (assistant) | openai (Azure AI Foundry gpt-4.1-mini, deployment from `AZURE_CHAT_DEPLOYMENT`), httpx (Ollama nomic-embed-text), pgvector, pypdf, python-docx — no LangChain/LlamaIndex, no OCR |
| Auth           | JWT (PyJWT, HS256) + bcrypt password hashing |

## Repository layout

```
InsuranceProj/
├── CLAUDE.md                  # This file
├── README.md                  # How to run the project
├── docs/                      # architecture.svg (source) + architecture.png (rendered)
├── database/                  # Local demo PostgreSQL data (git-ignored, not code)
├── backend/
│   ├── requirements.txt, .env.example
│   ├── seed.py                # Demo data (6 months of history) + waiting rules. --reset wipes and reloads
│   ├── uploads/               # Uploaded claim documents + knowledge/ documents (git-ignored, never served publicly)
│   ├── sample_docs/           # Demo knowledge base: plans/ (DOCX wordings), guides/ (DOCX + PDF), manifest.json
│   ├── scripts/               # make_sample_docs.py (+ sample_content.py text, simple_pdf.py PDF writer),
│   │                          #   load_sample_docs.py (indexes everything listed in manifest.json)
│   ├── tests/smoke_test.py    # End-to-end API test (76 checks) against the running server
│   ├── tests/ai_check.py      # Checks Ollama embeddings + Azure chat model are reachable
│   └── app/
│       ├── main.py            # Creates the app, registers the seven routers, guarded assistant storage setup
│       ├── core/              # config.py, database.py, security.py, dates.py (shared infrastructure)
│       └── services/
│           ├── user/          # register, login (issues JWT), profile, password change, manage clients
│           ├── policy/        # plan catalogue (covered/exclusions/ages), public endpoints, premium quote calculator
│           ├── purchase/      # buy with nominee, policy numbers, expiry, renewals, sales stats
│           ├── payment/       # simulated payments (card/UPI/net banking), failures, refunds, monthly revenue
│           ├── claim/         # claim workflow PENDING→UNDER_REVIEW→APPROVED/REJECTED→SETTLED, partial approval, documents
│           ├── notification/  # notifications (bell), support tickets, activity/audit log
│           └── assistant/     # "Policy Help" RAG: knowledge documents, hybrid search, coverage check
│                              #   (+ llm.py = only file calling Ollama/Azure, ingestion.py = extract + chunk)
└── frontend/
    ├── package.json, vite.config.js, index.html, .env.example
    ├── .claude/skills/frontend-development/SKILL.md
    └── src/  public/ plans/ auth/ client/ admin/ components/ layouts/ routes/ services/ context/ hooks/ utils/ assets/
```

## Backend service rules (keep services extractable)

Each service folder has the same four files:
`models.py` (tables) · `schemas.py` (request/response shapes) · `service.py` (business logic) · `router.py` (URLs).

1. A service reads/writes **only its own tables** (its own `models.py`).
2. To use another service's data, call that service's **`service.py` functions** — never import another
   service's `models.py`. (Later, these function calls become REST calls when the service is extracted.)
3. Link records across services with **plain integer IDs** (e.g. `policy_id`), no cross-service foreign keys.
4. Route handlers stay thin; logic lives in `service.py`.
5. Always use Pydantic schemas for input and output — never return raw ORM objects.
6. Errors use `HTTPException` with proper status codes (400, 401, 403, 404, 409) and a clear `detail`.
7. Every service's URLs live under its own prefix: `/api/users`, `/api/policies`, `/api/purchases`,
   `/api/payments`, `/api/claims`, `/api/notifications`, `/api/assistant`. Admin-only summary endpoints are `/stats` or `/summary`.
8. Prices are always calculated on the server (`policy_service.calculate_quote`) — never trust a price sent by the browser.
9. Important actions call `notification_service.log_activity(...)` so they appear in the admin Activity Log.
10. Helpers needed by several services go in `app/core/` (e.g. `dates.py`), not inside one service.
11. Uploaded files: check type (PDF/JPG/PNG) and size, store under a random name, serve only after a permission check.

## Assistant service rules ("Policy Help" RAG chatbot)

- **Flow (chat):** message (+ up to 6 earlier messages) → the client's ACTIVE policies
  (`purchase_service.list_active_for_user`) → **step 0 rewrite** (only with history: the latest message becomes a
  standalone question) → hybrid search per plan (3 chunks each) + "all plans" documents (4 chunks), numbered [1]..[n]
  → **step 1 decide** (`DECIDE_PROMPT` → one verdict per purchase; reasoning fields before `verdict`) →
  `apply_hard_rules` in Python → **step 2 explain** (`EXPLAIN_PROMPT`, given the FINAL verdicts → ChatGPT-style
  answer, key points, next steps, sources) → `consistent_answer` guard (an answer may not open with "Yes" when no
  policy is likely covered) → response: answer first, then policy cards (relevant first, unrelated ones marked
  `relevant=false`). Keep the steps separate: small models get inconsistent when one call does several jobs.
- **Model:** gpt-4.1-mini (non-reasoning, temperature 0) — chosen over gpt-4.1-nano for better rule-following
  (~11–12 s per answer). Do not switch to a reasoning model (GPT-5 family) or a Codex model without asking: they need
  `llm.py` changes (no `temperature`; Codex models may require the Responses API).
- **`llm.py` is the only file that calls AI models** (`embed()` → Ollama `/api/embed`; `chat_json()` → Azure via the
  `openai` library, temperature 0, `response_format` = Pydantic model, retry once, then "unclear" for every policy).
  Embedding prefixes: `search_document: ` for chunks, `search_query: ` for questions.
- **Tables** (own registry `AssistantBase`, created by `init_storage()` at startup, guarded): `knowledge_documents`,
  `knowledge_chunks` (Vector(EMBED_DIM) + HNSW cosine index, generated `tsv` + GIN index), `waiting_rules`.
  If pgvector/Ollama/Azure are unavailable or `ASSISTANT_ENABLED=false`, assistant endpoints return **503** and the rest
  of the app keeps working. `seed.py --reset` empties the knowledge base → reload with `scripts/load_sample_docs.py`.
- **Knowledge documents:** admin uploads PDF/DOCX only (text-based, no OCR; pages without text are skipped with a
  warning), ≤ `KNOWLEDGE_MAX_MB`. Chunking: headings → paragraphs → ~2000 chars with ~200 overlap; each chunk keeps
  document_id, plan_id (None = all plans), doc_type, version, page, section. A new version with the same title + plan
  sets older versions `is_active=False`. Plan wordings use Word "Heading 1/2" styles for sections; PDFs need
  numbered or ALL-CAPS headings; bullet lines ("- ") and page-number footers are handled by `ingestion.py`.
  Demo documents are listed in `sample_docs/manifest.json` (plan = plan name or null = all plans).
- **The model never decides facts Python can check:** expiry, waiting periods (`waiting_rules` vs `start_date`;
  the general wait is skipped for accidents when `accident_exempt`), and "person not insured" downgrade the verdict to
  `not_covered`. Purchase ids the client does not own are dropped. Citations are chunk numbers mapped by Python to
  (document, section, page), so they cannot be invented.
- Answers never state prices and never guarantee approval; every answer carries the disclaimer
  "Final decision is made during claim review". The situation text is not written to the activity log.
- Retrieval: vector top 20 + keyword top 20 (`websearch_to_tsquery`, ANDs turned into ORs) merged with RRF (k=60).
  Admin-only `POST /api/assistant/search` shows the chunks and ranks for debugging.

## Storage decisions

- Records + knowledge chunks (embeddings, indexes) live in PostgreSQL; uploaded files in `backend/uploads/`
  (`claims/`, `knowledge/`), private, random names, served only after a permission check.
- **No Azure Blob Storage for now** (single machine). Move uploads to a private Blob container only when deploying to
  App Service / Container Apps / several servers — via one shared storage helper in `app/core/` used by the claim and
  assistant services. `azure-storage-blob` is a new library → ask first.

## Not built yet (agreed design, do not build without the developer's OK)

- **Purchase document (KYC) verification:** the purchase wizard currently collects no documents. Planned: a
  "Documents" wizard step per plan category (ID proof; RC for motor; health declaration for health) → new purchase
  status `PENDING_VERIFICATION` → gpt-4.1-mini *reads* images into structured JSON (extract, never judge) → Python
  cross-checks (name ≈ profile, age from DOB = quoted age, not expired, ID format/checksum, right doc for plan) →
  admin verification queue approves/rejects. AI never approves alone; official checks (DigiLocker, Aadhaar eKYC,
  PAN, Vahan, CKYC) are simulated in the demo. Store only masked Aadhaar (last 4 digits); same upload rules as claims.

## Authentication & authorization

- Only the **User service** checks passwords and issues JWTs. Payload: `sub` (user id), `role` (`client`/`admin`), `name`, `exp`.
- Protect routes with the dependencies in `app/core/security.py`: `get_current_user`, `require_client`, `require_admin`.
- Clients may only access **their own** records (filter by `user.id`; return 404 for others' records).
- Admin accounts are created only by `seed.py`, never via public registration.
- Passwords are hashed with bcrypt. Never log passwords or tokens. Secrets go in `.env` (git-ignored).

## Running locally

See `README.md`. Summary: start the demo DB → `python seed.py` (or `--reset`) → `python scripts/load_sample_docs.py`
(needs Ollama) → `uvicorn app.main:app --reload --port 8000` → `npm run dev` in `frontend/`.
Demo logins: `admin@insurance.com / admin123`, `client@demo.com / client123`.

## Testing after each change

- Backend: run `python tests/smoke_test.py` (server must be running), then `python seed.py --reset` and
  `python scripts/load_sample_docs.py` to restore clean demo data (the test changes it); also try endpoints at
  http://localhost:8000/docs. `python tests/ai_check.py` checks the two AI models.
- If `--reload` does not pick up backend changes on Windows, stop and restart uvicorn.
- Frontend: `npx vite build` must succeed; then check the page in the browser.

## Do not

- Add new frameworks/libraries, Docker, or deployment config without asking (e.g. no LangChain/LlamaIndex, no OCR).
- Print or log the Azure API key, or send the client's situation text anywhere except the configured models.
- Put business logic in React components or FastAPI route functions.
- Commit `.env` files, `database/`, `node_modules/` or `.venv/`.
