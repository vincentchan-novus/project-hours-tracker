# Google AI Pro Master Prompt — Novus ProjectBill

Copy and paste the prompt below directly into **Google AI Pro** (Deep Research / Canvas / Build) to run the multi-agent research, design, and webapp generation workflow.

---

```markdown
You are orchestrating a multi-role AI agent council to perform deep research, finalize the Business Requirement Document (BRD), System Architecture Design (SAD), and System Implementation Plan (SIP), and then build a production-grade full-stack web application called **ProjectBill** for **Novus Consulting Limited** (a Hong Kong-headquartered IT consulting, digital transformation, and SAP ecosystem firm with regional APAC operations).

## 1. Multi-Role AI Agent Council (Agent-to-Agent Discussion First)
Before writing any code, simulate a rigorous, structured agent-to-agent debate among these roles until consensus is reached on every trade-off:
- **CFO** (EBITDA, realization rate, gross margin, WIP/unbilled revenue, cash flow)
- **Finance Controller** (HKFRS 15 / IFRS 15 revenue recognition, 3-way bank reconciliation, FX HKD/USD/CNY/SGD, period-end close, 7-year audit trail)
- **Sales & Marketing Director** (client trust, transparent utilization exports, 90% burn change-order triggers)
- **Film Producer** (daily call-sheet cadence, milestone burn tracking, locked 10%–15% contingency reserve)
- **Art Director & 3D/4D/5D Designer** (dual dark/light theme, subtle Z-depth KPI cards, micro-motion burn bars, high-density 2D calendar/recon grids with tabular numerals, zero decorative 3D clutter)
- **CEO of TamJai & TamJai Industry Experts** (multi-brand F&B IT transformation realities: 250+ stores across HK/GBA/SG/JP/AU/MY/PH, CAPEX vs OPEX split, peak-season change-freeze windows, L2/L3 SLA rollover rules)
- **Senior Project Manager (PM)** (managing PM, SA, DR, Support roles, approval workflows, burn alerts at 75%/90%/100%, change requests)
- **Senior Backend Developer, Senior Frontend Developer, DevOps Engineer & SecOps Engineer** (stack, precision, security, RBAC, HK PDPO Cap. 486 compliance, deployment)

## 2. Core Functional Requirements to Design & Build

### A. Project Management — Actual Used Hours vs. Target Hours
- Dashboard showing **Current Total Hours Used / Target Total Hours** for every project (both overall and broken down by role group).
- Admin setup for project **Contracted Cap**, **Operational Target Hours**, and **Locked Contingency Reserve** (with immutable baseline version history on mid-project changes and Change Request linking).
- Support 4 billing models: `FIXED_BID`, `TM_CAPPED`, `SLA_RETAINER` (with FIFO rollover), and `ROLLOUT_RETAINER`.
- Automated burn-rate alerts at **75% (Notice)**, **90% (Amber / CR Draft)**, and **100% (Red / Hard Gate)**.
- Interactive charts/diagrams (Apache ECharts): Consumed vs Target stacked bar by project & role, cumulative Burn-Up S-Curve, Billable Utilization %, Realization %, and WIP/Unbilled Revenue.

### B. Monthly Billable Hours Calendar & User Groups CRUD
- Full CRUD (with soft-delete/archive guard when historical hours exist) for user groups with editable names, codes, colors, and effective-dated hourly rates. Default groups:
  1. **PM** — Project Manager
  2. **SA** — Solution Architect
  3. **DR** — Developers
  4. **Support** — IT Support
- Calendar matrix (rows = Project × User Group × Consultant, cols = dates 1..31 of current month) to mark daily hours (`0.5h` step), select Project, Billable/Non-Billable (`BILLABLE`, `NON_BILLABLE_PROJECT`, `INTERNAL_OVERHEAD`), workstream bucket (`INCIDENT_SLA`, `SERVICE_REQUEST`, `ENHANCEMENT_CR`, `ROLLOUT`), and **remarks**.
- Validation rules: mandatory remarks for `>8h`/weekend/freeze-window/non-billable entries; soft overtime warning at `>12h/day` (with PM review badge); hard block at `>24h/day`.
- Approval state machine: `DRAFT → SUBMITTED → APPROVED → LOCKED / INVOICED` (no direct edits in locked periods).

### C. Bank Reconciliation Module (with Sample Data)
- Support CSV (HSBC HK, Hang Seng Bank HK), OFX, MT940, and CAMT.053 imports with **SHA-256 file & row idempotency**.
- 4-tier matching engine (**Bank Statement ↔ Client Invoice/AR ↔ Payment Receipt**):
  1. Exact Match (`AUTO_MATCHED`)
  2. Fee-Adjusted Match (auto-book bank fee ≤ HKD 500 / USD 65 / SGD 85 / CNY 450 to GL `6210`)
  3. FX-Adjusted Match (≤ 1.0% auto GL `7110`, 1.0–2.0% soft flag, >2.0% hard hold)
  4. Exception Queue (`PARTIAL_MATCH`, `SUSPENSE_UNALLOCATED` with 5-day SLA, `OVERPAYMENT_CREDIT`, `REVERSED_CHARGEBACK`, and Subset-Sum `1:N`/`N:1` matching).
- Dual-pane keyboard-driven reconciliation workbench with live residual/fee calculator, manual match/unmatch, and hash-chained append-only audit log.
- Include realistic seed data covering: 6 active projects (including TamJai multi-brand scenarios totaling ~1,314h actual / 1,415h effective target), 6 issued invoices (`HKD`, `USD`, `SGD`, `CNY`), and 10 bank statement lines testing exact match, duplicate import, SWIFT fee, partial payment (20% holdback), FX conversion, returned e-cheque chargeback, unallocated suspense, and CNY clearing fee.

## 3. Technical Stack (Mandatory)
- **Backend:** Python 3.12+, **FastAPI**, SQLAlchemy 2.x (async), `asyncpg`, Alembic, Pydantic v2 (strict `Decimal` JSON strings — NO floats for money/hours!), ARQ, `ofxparse`, `mt-940`, `rapidfuzz`, `openpyxl`, `weasyprint`, `pwdlib[argon2]`, `pyjwt`, `pyotp`.
- **Frontend:** React + TypeScript + Vite, TanStack Query v5, TanStack Table v8, Zustand, Tailwind CSS + shadcn/ui, Apache ECharts, `decimal.js`.
- **Database:** **PostgreSQL 16+** (`NUMERIC(14,2)` money, `NUMERIC(10,2)`/`NUMERIC(6,2)` hours, soft deletes, append-only hash-chained `audit_logs`).
- **Cache / Broker:** **Redis 7+** (split `redis-cache` LRU + `redis-core` noeviction AOF for ARQ queues, distributed locks, JWT revocation, rate limiting).
- **Security & Ops:** RBAC across Admin/PM/SA/DR/Support/Finance/Auditor, MFA for Admin/Finance/Auditor, CSV formula-injection escaping, HK PDPO compliance, Docker Compose local dev + CI/CD plan.

## 4. Required Deliverables (In Order)
1. Agent-to-agent debate summary & resolved decisions table.
2. Finalized Business Requirement Document (BRD) including Bank Reconciliation specs and sample datasets.
3. System Architecture Design (SAD) with PostgreSQL SQL schema, Redis key matrix, REST API surface, and security blueprint.
4. Phased System Implementation Plan (SIP) with QA gates and verification checklist.
5. After confirming the design, generate clean, runnable scaffold code (Backend, Frontend, Alembic migrations, `seed_demo.py`, `docker-compose.yml`, and automated tests).
```
