# Novus ProjectBill — System Implementation Plan (SIP)

**Duration:** 10 Weeks (5 × 2-Week Sprints)  
**Methodology:** Iterative Agile with strict Definition of Done (DoD), automated test gates, and Controller sign-off before Go-Live.

---

## 1. Phase-by-Phase Roadmap

| Sprint | Weeks | Milestone / Deliverables | Exit Criteria / QA Gate |
|---|---|---|---|
| **Sprint 1** | W1–W2 | **Foundation & Auth/RBAC** — Monorepo setup, `docker-compose.yml` (`postgres`, `redis-cache`, `redis-core`, `minio`, `api`, `worker`, `web`), Alembic initial schema migration, Argon2id/JWT/MFA auth, User Groups CRUD (`PM`, `SA`, `DR`, `Support` seeded), soft-delete guard, hash-chained `audit_logs`. | `mypy --strict`, `pytest` auth/RBAC matrix, soft-delete HTTP `409` test, audit mutation trigger test. |
| **Sprint 2** | W3–W4 | **Projects, Targets & Calendar Entry** — Clients/Projects CRUD (Brand/Region/Cost Center/Billing Model), Target Hours & Contingency Buffer setup, `project_target_history` versioning, `rate_cards`, `freeze_windows`, Monthly Billable Calendar UI with inline optimistic cell edits, remarks, daily `>12h` warning / `>24h` hard block. | Optimistic concurrency (`version` 409) verified, bulk copy-week tested, mid-month rate change snapshot test passes. |
| **Sprint 3** | W5–W6 | **Approvals, Dashboards & Executive Reporting** — Timesheet state machine (`DRAFT → SUBMITTED → APPROVED → LOCKED`), SLA FIFO rollover engine, Burn Alerts (`75%/90%/100%`), ECharts Actual vs Target / Burn-Up S-Curve / Role Mix dashboards, Redis caching + invalidation, Executive 1-click PDF & CSV/XLSX exports (with CSV injection escaping). | Dashboard p95 `< 250ms` cached; `hypothesis` Decimal rollup tests pass; October 2026 sample portfolio matches BRD totals exactly. |
| **Sprint 4** | W7–W8 | **Invoicing & Bank Reconciliation Workbench** — Invoice generation from `APPROVED` entries, atomic lock, CSV/OFX/MT940/CAMT.053 parser with `SHA-256` file & row idempotency, distributed import lock, 3-tier matching engine (Exact, Fee-Adjusted, FX-Adjusted, Fuzzy, Subset-Sum `N≤20`), Dual-pane keyboard-driven Workbench UI, chargeback reversal & suspense SLA alerts. | All 10 December 2026 HSBC/Hang Seng sample bank lines (`STMT-001`–`STMT-010`) resolve per BRD matrix! Zero float math anywhere. |
| **Sprint 5** | W9–W10 | **Security Hardening, UAT & Go-Live** — Security scans (`bandit`, `trivy`, `gitleaks`, OWASP ZAP smoke), Prometheus/Grafana/OpenTelemetry dashboards, automated backup/restore drill (`RPO ≤ 5m`, `RTO ≤ 30m`), PM + Finance Controller UAT sign-off, production rollout runbook. | Zero High/Critical CVEs, restore drill verified in staging, Controller & CFO sign-off on month-end lock checklist. |

---

## 2. Proposed Repository Layout

```text
ProjectBill/
├── docs/
│   ├── 01_BUSINESS_REQUIREMENT_DOCUMENT.md
│   ├── 02_SYSTEM_ARCHITECTURE_DESIGN.md
│   ├── 03_SYSTEM_IMPLEMENTATION_PLAN.md
│   └── 04_GOOGLE_AI_PRO_WEBAPP_PROMPT.md
├── backend/
│   ├── app/
│   │   ├── api/v1/          # FastAPI routers (auth, groups, projects, calendar, analytics, bank, recon, exports, audit)
│   │   ├── core/            # config, security, redis, locks, logging, decimal helpers
│   │   ├── models/          # SQLAlchemy 2.x async ORM models
│   │   ├── schemas/         # Pydantic v2 strict schemas (Decimal string mode)
│   │   ├── services/        # Business logic (timesheet, burn_alerts, sla_rollover, bank_parser, matcher, exports)
│   │   ├── worker.py        # ARQ worker settings & background jobs
│   │   └── main.py
│   ├── alembic/             # Database migrations
│   ├── scripts/seed_demo.py # Seeds PM/SA/DR/Support, Oct 2026 projects, Dec 2026 invoices & bank lines
│   ├── tests/               # Unit, integration (testcontainers), hypothesis property tests
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── api/             # Generated OpenAPI TypeScript client
│   │   ├── components/      # UI primitives (shadcn/ui), Z-depth KPI cards, theme switcher
│   │   ├── features/
│   │   │   ├── calendar/    # Interactive monthly billable heatmap grid
│   │   │   ├── dashboard/   # ECharts Actual vs Target, S-curve, Role Mix
│   │   │   ├── admin/       # User Groups CRUD, Projects, Target Hours, Freeze Windows
│   │   │   ├── invoices/    # Draft/Issued/Overdue invoice lifecycle
│   │   │   └── recon/       # Dual-pane Bank Reconciliation Workbench (keyboard shortcuts)
│   │   └── main.tsx
│   └── package.json
├── docker-compose.yml
└── .github/workflows/ci.yml
```

---

## 3. Sample Seed Data Checklist (`scripts/seed_demo.py`)
1. **Default Users & Roles:** Admin, PM, SA, DR, Support, Finance Controller, CFO, Auditor (with MFA flag demo-ready).
2. **User Groups:** `PM`, `SA`, `DR`, `SUP` with distinct semantic hex colors and effective-dated rate cards.
3. **Projects (Oct 2026):** All 6 projects from BRD §5.1 (`TJ-HK-POS26`, `TJ-GBA-LOY26`, `TJ-SLA-2026`, `TJ-MS-CK26`, `TJ-JP-AU26`, `APAC-PCG-26`) with exact hours totals (`1,314.0h` actual / `1,415.0h` effective target).
4. **Invoices & Bank Statement Lines (Dec 2026):** `INV-2026-101` to `INV-2026-106` plus `STMT-001` to `STMT-010` sample HSBC HK / Hang Seng CSV files covering exact match, duplicate, SWIFT fee, partial payment, FX conversion, returned e-cheque chargeback, unallocated suspense, and CNY clearing fee.

---

## 4. Key Risks & Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| **IEEE-754 floating-point drift in money/hours** | High | Strict `NUMERIC` in PG, `Decimal` strings in JSON, `decimal.js` on frontend, `hypothesis` tests in CI. |
| **Bank statement format variations (HSBC/HASE)** | Medium | Adapter pattern per bank/format (`csv`, `ofx`, `mt940`, `camt053`) + golden-file fixture tests. |
| **Subset-sum CPU spike on large open AR pools** | Medium | Candidate pruning by client, cap `N ≤ 20`, 250ms budget inside `heavy` ARQ worker queue. |
| **Evicted jobs or locks in Redis** | High | Physically split `redis-cache` (`allkeys-lru`) and `redis-core` (`noeviction` + AOF). |
| **User resistance to daily time logging** | Medium | 1-click/drag calendar cells, copy-previous-week, inline remarks only on exceptions. |
