# Project Hours Tracker

Enterprise web application for **Novus Consulting Limited** (Hong Kong):
- **Project Management — Actual Used Hours vs. Target Hours** (Burn alerts at 75% / 90% / 100%, immutable baseline version history, SLA rollover pools, ECharts S-curve & role mix).
- **Monthly Billable Hours Calendar & User Groups CRUD** (`PM`, `SA`, `DR`, `SUP` with soft-delete guard, `>12h` overtime review warning, `>24h` hard block, remarks).
- **Bank Reconciliation Workbench** (HSBC HK / Hang Seng CSV import, SHA-256 file & row deduplication, 4-tier matching engine: Exact, Fee-Adjusted GL `6210`, FX-Adjusted GL `7110`, Partial Payment, Returned e-Cheque Chargeback, Unallocated Suspense GL `2190`).
- **Append-Only SHA-256 Hash-Chained Audit Log**.

## Finalized Design Documents
- [01_BUSINESS_REQUIREMENT_DOCUMENT.md](docs/01_BUSINESS_REQUIREMENT_DOCUMENT.md)
- [02_SYSTEM_ARCHITECTURE_DESIGN.md](docs/02_SYSTEM_ARCHITECTURE_DESIGN.md)
- [03_SYSTEM_IMPLEMENTATION_PLAN.md](docs/03_SYSTEM_IMPLEMENTATION_PLAN.md)
- [04_GOOGLE_AI_PRO_WEBAPP_PROMPT.md](docs/04_GOOGLE_AI_PRO_WEBAPP_PROMPT.md)

## Quick Start (Local Python 3.12+)
```powershell
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```
Open `http://127.0.0.1:8000` (API docs at `http://127.0.0.1:8000/docs`).

## Production / Docker Stack (PostgreSQL 16 + Dual Redis 7)
```powershell
docker compose up --build
```
Starts PostgreSQL 16, `redis-cache` (`allkeys-lru`), `redis-core` (`noeviction` + AOF), and the FastAPI app automatically seeded with the October 2026 projects and December 2026 HSBC/Hang Seng invoices & bank lines.

## Run Automated Tests
```powershell
cd backend
python -m pytest -v
```
