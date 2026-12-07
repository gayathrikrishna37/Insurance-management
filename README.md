# SecureLife — Insurance Management System (local MVP)

React + FastAPI + PostgreSQL. One React app (Client + Admin modules), one FastAPI backend with seven
service modules (User, Policy, Purchase, Payment, Claim, Notification, Assistant), simulated payments, and a
RAG "Policy Help" chatbot (pgvector + local Ollama embeddings + gpt-4.1-mini on Azure AI Foundry).

**Architecture diagram:** [docs/architecture.png](docs/architecture.png) (source: `docs/architecture.svg`) — users,
frontend modules, the seven backend services, the Policy Help pipeline, the KYC check, AI models, database tables and
file storage.

**AI pipelines diagram:** [docs/ai-pipeline.png](docs/ai-pipeline.png) (source: `docs/ai-pipeline.svg`, made by
`docs/make_ai_diagram.py`) — step by step what the AI does in the three AI features and where RAG comes in:

| Feature | AI reads documents? | RAG (searches the policy wording)? | Who decides? |
|---------|---------------------|------------------------------------|--------------|
| KYC check when buying | Yes (ID / RC) | **No** — nothing to look up | Python checks, admin can override |
| Automatic claim check | Yes (bills, reports) | **Yes**, once — "is this covered by the plan?" | Python checks, admin can override |
| Policy Help chat | No | **Yes**, for every answer | AI verdict + Python hard rules |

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
- **Client:** purchase wizard (price → nominee → review → **documents (AI ID check)** → pay → certificate), My Policies with PDF certificate,
  renewal (the demo's Family Health Shield expires in a few days), payment receipts (PDF), claims with an
  **automatic AI check** and a progress timeline, support tickets, change password, notification bell, dark mode.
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
- **Client → KYC document check** (before paying for a new policy): upload a photo or PDF of a photo ID (+ the vehicle
  RC for Motor plans). gpt-4.1-mini **reads** the document; Python **checks** it (right document, name = profile name,
  number format / Aadhaar checksum, not expired, age = quoted age). Result in ~2–5 s per file: **verified** → pay,
  **not accepted** → reasons + upload again, **being checked by our team** → an admin decides. Test files (SPECIMEN,
  fake data) for `client@demo.com` (age 34) are in `backend\sample_docs\kyc\`: `pass_*` are approved (including a PNG
  photo), `fail_*` are rejected (other person's name, wrong Aadhaar checksum, expired licence).
  For a **new account**: register as **Alice Bob**, enter **age 31** and 1 member when buying, and upload
  `pass_alice_bob_pan.pdf` (or `_aadhaar.pdf`) + `pass_alice_bob_rc.pdf` for a Motor plan.
  Regenerate the PDFs with `.venv\Scripts\python scripts\make_kyc_samples.py`.
- **Admin → KYC Verification:** queue of checked documents ("Needs review" first) showing what the AI read and every
  check; approve or reject (reason required) to override the AI until the policy is paid for.
- **Client → File a claim (AI decides basic claims):** My Claims → New claim. The form shows the policy details,
  the claim types for that plan, your personal info (pre-filled from the profile), who was affected, one upload box
  per document the claim type needs (bills, medical documents, accident/police report) and your earlier claims on the
  policy. gpt-4.1-mini **reads** the documents, Policy Help checks the policy wording, Python **decides**
  (~8–20 s): **approved** (payout = smallest of claimed amount, bill total and cover left), **rejected** (only for
  facts Python can prove, e.g. waiting period), or **sent to the claims team** when anything is unclear. Test files
  (SPECIMEN, fake data) are in `backend\sample_docs\claims\`; regenerate them on the demo day with
  `.venv\Scripts\python scripts\make_claim_samples.py` (their dates are 5 days before today). As `client@demo.com`:
  1. Family Health Shield (the older one, `SL-2025-000001`) → *Hospitalisation* → person *Mother*, name
     *Kamala Client*, incident date = 5 days ago, amount 45000, bill `health_hospital_bill.pdf` + medical
     `health_discharge_summary.pdf` → **approved by the AI for ₹42,500** (the bill total).
  2. Same, but with the bill `health_bill_wrong_patient.pdf` → **sent to the claims team** (bill names someone else).
  3. Comprehensive Car Cover → *Accident damage* → incident 5 days ago, amount 38000, bill
     `motor_repair_estimate.pdf` + report `motor_police_report.pdf` → **approved for ₹36,800**.
  4. As the self-registered **Alice Bob** (new Motor policy, see KYC above) → *Accident damage* → incident date =
     **today**, amount 38000, bill `alice_bob_motor_repair_estimate.pdf` + report `alice_bob_motor_police_report.pdf`
     → **approved for ₹37,500** (these two are dated today, so the accident is not before the policy started).
- **Admin → Claims desk:** "Needs action" lists claims the AI sent to the team; "Decided by AI" lists the AI's
  decisions. Each claim shows the AI's checks, the calculated payout, the policy wording used, what the AI read from
  every document and the client's other claims. Approve (fully/partially) or reject, and **change any decision**
  (the AI's or an admin's) until the claim is settled.
- **Admin:** dashboard and reports with charts, client details, plan management, claims desk, refunds, support
  desk, activity log, CSV export on every table,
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

## Run everything in Docker (one container per service)

Needs Docker Desktop. Each of the seven services has its own Dockerfile (`backend\app\services\<name>\Dockerfile`),
plus `gateway\Dockerfile` (nginx, forwards `/api/<service>/...` to the right container) and `frontend\Dockerfile`
(builds the React app and serves it with nginx). `docker-compose.yml` starts all of them together.

| Container | Image | Address on your laptop |
|-----------|-------|------------------------|
| frontend | `insurance-frontend` | http://localhost:3000 (open the app here) |
| gateway | `insurance-gateway` | http://localhost:8000/api (same API address as before) |
| user / policy / purchase / payment / claim / notification / assistant | `insurance-<name>-service` | http://localhost:8001/docs … 8007/docs (each service's own API docs) |
| postgres | `pgvector/pgvector:pg16` (official) | localhost:5434 (separate from the local demo DB on 5433) |

All seven service images contain the same backend code; the `SERVICES` setting in each Dockerfile switches on only that
service's URLs (see `backend\app\main.py`). They share one database and one `uploads` volume. Ollama keeps running on
the laptop (containers reach it at `host.docker.internal:11434`); secrets are read from `backend\.env` when a container
starts and are **never copied into an image** (see `backend\.dockerignore`).

Stop the local `uvicorn` first (both use port 8000). From the project folder:
```powershell
docker compose build                 # build the 9 images (first time ~5 minutes)
docker compose up -d                 # start all 10 containers in the background
docker compose ps                    # all should say "healthy" / "Up"
# first time only: fill the new database with demo data and the knowledge base
docker compose exec user-service python seed.py
docker compose exec user-service python scripts/load_sample_docs.py
```
Useful: `docker compose logs -f claim-service` (one service's log), `docker compose down` (stop; data is kept in the
`pgdata` and `uploads` volumes), `docker compose down -v` (stop **and delete** the Docker database and uploads).
After a code change: `docker compose up -d --build`. The smoke test works unchanged against the containers
(`cd backend` then `.venv\Scripts\python tests\smoke_test.py`, then reset with
`docker compose exec user-service python seed.py --reset` + `load_sample_docs.py`).

**Push the images to Docker Hub** (needs a free account at hub.docker.com):
```powershell
docker login                         # asks for your Docker Hub username + password/access token
$env:DOCKERHUB_USER="<your-username>"
docker compose build                 # names the images <your-username>/insurance-...:1.0
docker compose push                  # uploads the 9 images (public by default)
```
**Run from Docker Hub on another machine:** copy `docker-compose.yml` and `backend\.env` there, set
`DOCKERHUB_USER`, then `docker compose pull` and `docker compose up -d` (no source code needed). Use `TAG=1.1` for a
new version.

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
   need a code change in `backend\app\core\llm.py` (they do not accept `temperature`).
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
With the backend running: `cd backend` then `.venv\Scripts\python tests\smoke_test.py` (100 checks for all
services incl. the KYC check, the claim assessment and the assistant; the AI checks are
skipped with a message if Ollama/Azure are offline, and the KYC test then approves the documents as admin).
Optional setting in `backend\.env`: `CLAIM_AUTO_APPROVE_LIMIT=100000` (larger payouts always go to an admin).
The test creates extra data, so afterwards run `.venv\Scripts\python seed.py --reset` and
`.venv\Scripts\python scripts\load_sample_docs.py` for a clean demo.

## Storage used
- **Database** (`insurance_db`, ~11 MB with demo data): all records, plus the knowledge base chunks — 147 chunks take
  ~1.6 MB (768-number embeddings + vector index + keyword index). Rough growth: ~10 KB per chunk.
- **Files** in `backend\uploads\` (private, random names): `claims\` (claim documents), `kyc\` (ID / RC documents
  uploaded when buying; only a masked Aadhaar number is stored in the database) and `knowledge\` (indexed
  PDF/DOCX, ~0.6 MB). `backend\sample_docs\` holds the demo knowledge base source files (~0.6 MB).
- **Azure Blob Storage is not needed** on a single PC/VM (back up `uploads\` with the database). It becomes necessary
  on Azure App Service / Container Apps or with several backend servers, whose local disks are not shared or permanent.

## Not built yet (discussed, planned)
- Names of the insured family members per policy (the claim check only knows how many people are covered).
- Health declaration step for health plans; real government ID lookups (DigiLocker, Aadhaar eKYC, PAN, Vahan) —
  the KYC check only verifies what is printed on the document.
- Azure Blob Storage for uploads (only when deploying to the cloud), cloud deployment, real payment gateway,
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
