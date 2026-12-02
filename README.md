# SecureLife — Insurance Management System (local MVP)

React + FastAPI + PostgreSQL. One React app (Client + Admin modules), one FastAPI backend with seven
service modules (User, Policy, Purchase, Payment, Claim, Notification, Assistant), simulated payments, and a
RAG "Policy Help" chatbot (pgvector + local Ollama embeddings + gpt-4.1-mini on Azure AI Foundry).

**Architecture diagram:** [docs/architecture.png](docs/architecture.png) (source: `docs/architecture.svg`) — users,
frontend modules, the seven backend services, the Policy Help pipeline, AI models, database tables and file storage.

## Demo logins

| Role   | Email                 | Password  |
|--------|-----------------------|-----------|
| Admin  | admin@insurance.com   | admin123  |
| Client | client@demo.com       | client123 |

Other demo clients (e.g. `priya@example.com`) also use the password `client123`.

**Payment test data (simulated):** any 16-digit card number with a future expiry works.
A card ending in **0002** is declined, so you can demo a failed payment. UPI IDs look like `name@okbank`.

## What you can demo
- **Public site** (no login): home page, plan catalogue with filters, plan details with a live price calculator, compare up to 3 plans.
- **Client:** 5-step purchase wizard (price → nominee → review → pay → certificate), My Policies with PDF certificate,
  renewal (the demo's Family Health Shield expires in a few days), payment receipts (PDF), claims with document
  upload and a progress timeline, support tickets, change password, notification bell, dark mode.
- **Client → Policy Help** (AI chat): ask in your own words and get a ChatGPT-style answer (key points, what to do
  next, sources), followed by your policies that apply (others are folded away). Follow-up questions work
  ("what about my father?"); "New chat" starts over. Try these as `client@demo.com` (also one-click examples):
  1. *"My mother was hospitalised 4 days for dengue"* → old Family Health Shield **likely covered** (with a
     **File claim** button that opens the claim form pre-filled), the new Family Health Shield (bought 2 weeks ago)
     **not covered: inside the 30-day waiting period**, car policy not covered.
  2. *"I want to get cosmetic surgery on my nose"* → **not covered** (exclusion), citing the Exclusions section.
  3. *"My father needs a knee replacement operation next month"* → **not covered: joint-replacement waiting period**
     with the exact date it ends.
  4. *"My car was stolen from outside my house"* → Comprehensive Car Cover **likely covered**, with the FIR steps from
     the Motor Claims Handbook; the health policies are folded under "Other policies".
- **Admin:** dashboard and reports with charts, client details, plan management, claims desk (review → approve
  fully/partially or reject → settle), refunds, support desk, activity log, CSV export on every table,
  **Knowledge Base** (upload PDF/DOCX policy documents for Policy Help, versions, reindex).

## How to run (3 terminals, from the project folder)

**1. Start the demo database** (a private PostgreSQL on port 5433, password `demo123`)
```powershell
& "C:\Program Files\PostgreSQL\16\bin\pg_ctl.exe" -D database\pgdata -o "-p 5433" -l database\postgres.log start
```
(To stop it: same command with `stop` instead of `start`.)

**2. Start the backend** → http://localhost:8000/docs
```powershell
cd backend
.venv\Scripts\python seed.py          # first time only (use --reset to wipe and reload demo data)
.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

**3. Start the frontend** → http://localhost:5173
```powershell
cd frontend
npm run dev
```

## Policy Help (RAG chatbot) setup
The rest of the app works without this; Policy Help and the Knowledge Base page then show "offline" (HTTP 503).

1. **pgvector** must be installed in PostgreSQL 16 (it is on this machine). The backend runs
   `CREATE EXTENSION IF NOT EXISTS vector` and creates its tables automatically on startup.
2. **Ollama** (local embeddings) must be running on http://localhost:11434 with the embedding model:
   ```powershell
   ollama pull nomic-embed-text
   ```
3. **Azure AI Foundry** chat model: put your values in `backend\.env` (never commit this file):
   ```
   AZURE_FOUNDRY_ENDPOINT=https://<resource>.services.ai.azure.com/api/projects/<project>/openai/v1
   AZURE_FOUNDRY_API_KEY=<your key>
   AZURE_CHAT_DEPLOYMENT=gpt-4.1-mini-1
   ```
   `AZURE_CHAT_DEPLOYMENT` is the **deployment name** you chose in Foundry. gpt-4.1-mini is recommended: compared with
   gpt-4.1-nano it follows the rules much better (correct time limits, fewer assumptions) for ~3 s more per answer
   (about 11–12 s). Switching model = change this line and restart the backend. Reasoning models (GPT-5 family) would
   need a code change in `llm.py` (they do not accept `temperature`).
   Other settings (with defaults): `ASSISTANT_ENABLED=true`, `OLLAMA_URL`, `OLLAMA_EMBED_MODEL=nomic-embed-text`,
   `EMBED_DIM=768`, `KNOWLEDGE_MAX_MB=15`. See `backend\.env.example`.
4. Check both models: `cd backend` then `.venv\Scripts\python tests\ai_check.py`.
5. **Load the sample knowledge documents** (needed after every `seed.py --reset`, which empties the knowledge base):
   ```powershell
   cd backend
   .venv\Scripts\python scripts\load_sample_docs.py     # 21 documents (14 DOCX + 7 PDF), ~2 minutes
   ```
   The knowledge base lives in `backend\sample_docs\`: `plans\` (one policy wording per plan), `guides\` (FAQ, claim
   guidelines, glossary, cashless guide, motor/travel/home/life handbooks, critical illness list, ...) and
   `manifest.json` (title, type and plan of every file). To regenerate it from the plans in the database:
   `.venv\Scripts\python scripts\make_sample_docs.py` (text in `scripts\sample_content.py`; PDFs are written by the
   small built-in `scripts\simple_pdf.py`, no extra library). Admins can also upload PDF/DOCX on **Admin → Knowledge Base**.

## Test the backend
With the backend running: `cd backend` then `.venv\Scripts\python tests\smoke_test.py` (76 checks: 54 for the
original services + 22 for the assistant; the AI checks are skipped with a message if Ollama/Azure are offline).
The test creates extra data, so afterwards run `.venv\Scripts\python seed.py --reset` and
`.venv\Scripts\python scripts\load_sample_docs.py` for a clean demo.

## Storage used
- **Database** (`insurance_db`, ~11 MB with demo data): all records, plus the knowledge base chunks — 147 chunks take
  ~1.6 MB (768-number embeddings + vector index + keyword index). Rough growth: ~10 KB per chunk.
- **Files** in `backend\uploads\` (private, random names): `claims\` (claim documents) and `knowledge\` (indexed
  PDF/DOCX, ~0.6 MB). `backend\sample_docs\` holds the demo knowledge base source files (~0.6 MB).
- **Azure Blob Storage is not needed** on a single PC/VM (back up `uploads\` with the database). It becomes necessary
  on Azure App Service / Container Apps or with several backend servers, whose local disks are not shared or permanent.

## Not built yet (discussed, planned)
- **Document (KYC) verification at purchase** — today the purchase wizard asks for no documents and age is
  self-declared. Planned design: upload step per plan category (ID proof, RC for motor, health declaration) →
  gpt-4.1-mini reads the image into structured data → Python cross-checks (name, age vs date of birth, expiry, ID
  format) → admin approves in a verification queue (new status `PENDING_VERIFICATION`). The AI never approves on its
  own; official checks (DigiLocker, Aadhaar eKYC, PAN, Vahan) would be simulated in the demo.
- Azure Blob Storage for uploads (only when deploying to the cloud), Docker / deployment, real payment gateway,
  real e-mail/SMS.

## First-time setup on a new machine
```powershell
# Database (once)
mkdir database
"demo123" | Out-File -Encoding ascii $env:TEMP\pw.txt
& "C:\Program Files\PostgreSQL\16\bin\initdb.exe" -D database\pgdata -U postgres --pwfile=$env:TEMP\pw.txt -A scram-sha-256 -E UTF8
# start it (step 1 above), then:
$env:PGPASSWORD="demo123"; psql -h localhost -p 5433 -U postgres -c "CREATE DATABASE insurance_db;"

# Backend (once) - then fill in the Azure values in .env
cd backend; python -m venv .venv; .venv\Scripts\pip install -r requirements.txt; copy .env.example .env
# Policy Help: install pgvector for PostgreSQL 16 (build from https://github.com/pgvector/pgvector with
# Visual Studio C++ build tools: nmake /F Makefile.win, then nmake /F Makefile.win install), install Ollama,
# ollama pull nomic-embed-text, then after seeding: .venv\Scripts\python scripts\load_sample_docs.py

# Frontend (once)
cd frontend; npm install; copy .env.example .env
```
