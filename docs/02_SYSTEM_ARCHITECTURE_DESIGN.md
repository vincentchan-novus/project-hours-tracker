# Novus ProjectBill — System Architecture Design (SAD)

**Version:** 1.0 (Finalized Pre-Implementation Baseline)  
**Target Stack:** Python 3.12+ (**FastAPI**) · React 19 + TypeScript + **Vite** · **PostgreSQL 16+** · **Redis 7+** (Dual Instance)  

---

## 1. High-Level System Architecture

```mermaid
flowchart LR
  User["Browser (PM / SA / DR / Support / Finance / Admin)"]
  Nginx["Nginx / Reverse Proxy (TLS 1.3 + SPA Static)"]
  API["FastAPI Service (Python 3.12 async)"]
  Worker["ARQ Async Worker (Imports / Matcher / PDF / XLSX)"]
  PG[("PostgreSQL 16+ (Primary + WAL PITR)")]
  RCache[("Redis Cache (allkeys-lru, ephemeral)")]
  RCore[("Redis Core (noeviction, AOF)")]
  S3[("MinIO / S3 (Bank Files & Exports, AES-256)")]

  User --> Nginx
  Nginx --> API
  API --> PG
  API --> RCache
  API --> RCore
  API --> S3
  RCore --> Worker
  Worker --> PG
  Worker --> S3
```

### Architecture Decisions Summary
- **FastAPI over Django:** Slimmer image (~120–160 MB), native `asyncpg` + `redis.asyncio`, strict Pydantic v2 `Decimal` string serialization, OpenAPI 3.1 auto-codegen to TypeScript. Django's missing batteries mitigated with explicit RBAC middleware, `pwdlib[argon2]`, `pyjwt` (EdDSA/RS256), `pyotp` TOTP MFA, CSRF double-submit header, and CI contract tests.
- **React + Vite over Next.js / HTMX:** Authenticated internal tool needs zero SSR/SEO; Vite provides static output + rich interactive monthly calendar grid, ECharts drilldowns, and keyboard-driven dual-pane bank reconciliation workbench.
- **ARQ over Celery:** Zero sync/async impedance mismatch with SQLAlchemy 2.x async; runs on `redis-core`.
- **Dual Redis 7+ Instances:**
  - `redis-cache` (`allkeys-lru`, persistence off): Dashboard caches, calendar matrices, rate limits.
  - `redis-core` (`noeviction`, `appendonly yes`): ARQ job queues, distributed import/recon locks, JWT revocation, idempotency replay keys.
- **Strict Decimal Arithmetic:** Zero `float` / `REAL` / `DOUBLE PRECISION` for money or hours anywhere across PostgreSQL, Python, JSON, or TypeScript (`decimal.js`).

---

## 2. Technology & Package Matrix

### Backend (`Python 3.12+`)
- **API / Runtime:** `fastapi`, `uvicorn[standard]`, `uvloop`, `httptools`
- **Database / ORM:** `sqlalchemy[asyncio]>=2.0`, `asyncpg`, `alembic`
- **Validation / Config:** `pydantic>=2.7`, `pydantic-settings`
- **Cache / Queue / Locks:** `redis[hiredis]>=5.0`, `arq`
- **Auth / Crypto:** `pwdlib[argon2]`, `pyjwt[crypto]`, `pyotp`, `cryptography`
- **Bank Import & Matching:** `ofxparse`, `mt-940`, `lxml` (CAMT.053 XML), `openpyxl`, `rapidfuzz`
- **Exports / PDF:** `weasyprint`, `openpyxl`, `jinja2`
- **Observability:** `structlog`, `opentelemetry-distro`, `prometheus-fastapi-instrumentator`
- **Testing:** `pytest`, `pytest-asyncio`, `httpx`, `testcontainers`, `hypothesis`

### Frontend (`Node 22 LTS`)
- `react`, `typescript`, `vite`, `react-router-dom`
- `@tanstack/react-query` v5, `@tanstack/react-table` v8, `zustand`
- `echarts` (Actual vs Target bars, burn-up S-curve, role mix)
- `tailwindcss`, `shadcn/ui` (Radix UI), `lucide-react`
- `react-hook-form`, `zod`, `decimal.js`, `date-fns`
- Codegen: `@hey-api/openapi-ts` (from FastAPI `/openapi.json`)

---

## 3. Core Entity-Relationship Diagram

```mermaid
erDiagram
  USERS ||--o{ USER_GROUP_MEMBERSHIPS : belongs_to
  USER_GROUPS ||--o{ USER_GROUP_MEMBERSHIPS : contains
  CLIENTS ||--o{ PROJECTS : owns
  PROJECTS ||--o{ PROJECT_GROUP_TARGETS : defines
  USER_GROUPS ||--o{ PROJECT_GROUP_TARGETS : targeted_for
  PROJECTS ||--o{ PROJECT_TARGET_HISTORY : versions
  PROJECTS ||--o{ CHANGE_REQUESTS : tracks
  PROJECTS ||--o{ TIME_ENTRIES : logs
  USERS ||--o{ TIME_ENTRIES : submits
  USER_GROUPS ||--o{ TIME_ENTRIES : billed_as
  CLIENTS ||--o{ INVOICES : billed
  INVOICES ||--o{ INVOICE_LINES : itemizes
  BANK_ACCOUNTS ||--o{ BANK_IMPORT_BATCHES : imports
  BANK_IMPORT_BATCHES ||--o{ BANK_TRANSACTIONS : parses
  BANK_TRANSACTIONS ||--o{ RECONCILIATION_MATCHES : clears
  INVOICES ||--o{ RECONCILIATION_MATCHES : settled_by
```

---

## 4. PostgreSQL 16+ Database Schema (Harmonized Blueprint)

Key extensions: `pgcrypto`, `citext`. All money fields `NUMERIC(14,2)`, hours `NUMERIC(10,2)` / `NUMERIC(6,2)`, FX rates `NUMERIC(14,6)`.

### Core Tables
1. **`users`** — `id`, `email` (`citext` unique), `full_name`, `password_hash` (Argon2id), `role` (`admin|pm|sa|dr|support|finance|auditor`), `mfa_enabled`, `mfa_secret_enc` (`bytea`, AES-256-GCM), `is_active`, `deleted_at`, `deleted_by`.
2. **`user_groups`** — `id`, `code` (`PM`, `SA`, `DR`, `SUP`), `name`, `description`, `default_hourly_rate`, `color_hex`, `is_active`, `deleted_at`, `deleted_by` (partial unique index `WHERE deleted_at IS NULL`).
3. **`user_group_memberships`** — `id`, `user_id`, `user_group_id`, `is_primary`, `effective_from`, `effective_to`.
4. **`clients`** — `id`, `code`, `legal_name`, `display_aliases text[]` (fuzzy match engine), `currency`, `payment_terms_days`, `billing_email`, `is_active`, `deleted_at`.
5. **`projects`** — `id`, `client_id`, `code`, `name`, `brand_tag`, `region_tag`, `cost_center`, `billing_model` (`fixed_bid|tm_capped|sla_retainer|rollout_retainer`), `status`, `currency`, `contracted_cap_hours`, `operational_target_hours`, `contingency_buffer_hours`, `budget_amount`, `start_date`, `end_date`, `pm_user_id`, `deleted_at`.
6. **`project_group_targets`** — Monthly target hours & effective rate per `(project_id, user_group_id, period_month)`.
7. **`project_target_history`** — Immutable baseline versioning (`version`, `old_target_hours`, `new_target_hours`, `change_reason`, `change_request_id`, `actor_user_id`, `approved_by`, `created_at`).
8. **`rate_cards`** — Effective-dated role rates per client/contract (`role_group_id`, `currency`, `hourly_rate`, `after_hours_multiplier`, `holiday_multiplier`, `effective_from`, `effective_to`).
9. **`change_requests`** — `cr_code`, `project_id`, `delta_hours`, `commercial_fee`, `status` (`proposed|approved|rejected`), `attachment_storage_key`, `approved_by`, `approved_at`.
10. **`freeze_windows` & `public_holidays`** — Calendar shading & override rules by region/brand.
11. **`sla_retainer_rollovers`** — Monthly pool, `rollover_in_hours`, `rollover_consumed_hours` (FIFO), `expired_hours`, `overflow_hours`.
12. **`time_entries`** — `id`, `project_id`, `user_id`, `user_group_id`, `work_date`, `hours` (`CHECK > 0 AND <= 24.00`), `work_type` (`billable|non_billable_project|internal_overhead`), `workstream_bucket` (`incident_sla|service_request|enhancement_cr|rollout|internal_non_billable`), `rate_multiplier`, `billable_rate` (snapshot at `work_date`), `billable_amount` (generated column), `ticket_or_cr_ref`, `remarks`, `overtime_review_flag`, `status` (`draft|submitted|approved|locked|rejected`), `version` (optimistic locking), `approved_by`, `approved_at`.
13. **`period_locks`** — `(period_month, scope, status, locked_by, locked_at, controller_signoff, cfo_signoff)`.
14. **`invoices` & `invoice_lines`** — `invoice_no`, `client_id`, `project_id`, `currency`, `issue_date`, `due_date`, `subtotal_amount`, `tax_amount`, `total_amount`, `paid_amount`, `outstanding_amount` (generated), `status`, `booked_fx_rate`, `capex_opex_tag`, `version`.
15. **`bank_accounts`** — `account_name`, `bank_name`, `account_no_masked`, `account_no_enc` (`bytea`), `currency`.
16. **`bank_import_batches`** — `file_format` (`csv|ofx|mt940|camt053`), `original_filename`, `file_hash` (`UNIQUE` SHA-256), `storage_key`, `status`, `total_rows`, `inserted_rows`, `duplicate_rows`, `error_summary jsonb`.
17. **`bank_transactions`** — `bank_account_id`, `import_batch_id`, `txn_hash` (`UNIQUE` fingerprint), `value_date`, `posting_date`, `direction` (`credit|debit`), `amount`, `currency`, `payment_channel` (`FPS|CHATS|SWIFT|E-CHQ|AUTOPAY|FEE`), `bank_reference`, `counterparty_name`, `remittance_info`, `raw_payload jsonb`, `recon_status` (`unmatched|suggested|matched|partially_matched|suspense|reversed|ignored|blocked_duplicate`), `matched_amount`, `version`.
18. **`reconciliation_matches`** — Many-to-many join (`bank_transaction_id`, `invoice_id`, `allocated_amount`, `bank_fee_amount`, `fx_variance_amount`, `fx_rate_used`, `gl_account_code`, `method`, `confidence_score`, `is_active`, `matched_by`, `unmatched_by`, `note`).
19. **`audit_logs`** — Append-only hash-chained (`prev_hash`, `row_hash`, trigger `forbid_audit_mutation()` blocking `UPDATE`/`DELETE`).

---

## 5. Redis 7+ Key Design Matrix

| Key Pattern | Instance | TTL | Purpose / Invalidation |
|---|---|---|---|
| `pb:{env}:dash:hours:{month}:{project\|all}:{group\|all}` | `redis-cache` | 5 min | Actual vs Target KPIs & chart JSON; invalidated on timesheet/target write |
| `pb:{env}:cal:matrix:{month}:{group\|all}` | `redis-cache` | 2 min | Pre-aggregated monthly billable calendar grid |
| `pb:{env}:rl:ip:{ip}:{bucket}` / `rl:user:{uid}:{bucket}` | `redis-cache` | 60 s | Rate limits (`login` 5/m, `import` 10/m, API 120/m) |
| `pb:{env}:auth:revoked_jti:{jti}` | `redis-core` | JWT TTL | Immediate access/refresh token revocation |
| `pb:{env}:auth:rt_family:{family_id}` | `redis-core` | 7 d | Refresh token rotation & reuse detection |
| `pb:{env}:lock:bank_import:{bank_account_id}` | `redis-core` | 120 s | Distributed lock for concurrent statement uploads |
| `pb:{env}:lock:recon_txn:{txn_id}` | `redis-core` | 15 s | Prevents double-matching same transaction |
| `pb:{env}:idem:{user_id}:{key}` | `redis-core` | 24 h | Idempotency replay cache for financial POSTs |
| `arq:queue:{default\|heavy}` | `redis-core` | Persistent | Background parsing, subset-sum matcher, PDF/XLSX exports |

---

## 6. REST API Surface (`/api/v1`)

- **Auth & Users:** `POST /auth/login`, `/auth/mfa/verify`, `/auth/mfa/setup`, `/auth/refresh`, `/auth/logout`, `GET /auth/me`, CRUD `/users`.
- **User Groups:** `GET/POST /user-groups`, `GET/PATCH/DELETE /user-groups/{id}` (soft delete), `POST /user-groups/{id}/restore`, `PUT /user-groups/{id}/members`.
- **Clients & Projects:** CRUD `/clients`, CRUD `/projects`, `GET/PUT /projects/{id}/targets?month=YYYY-MM`, `GET /projects/{id}/target-history`, CRUD `/change-requests`.
- **Time Entries & Calendar:** `GET /calendar?month=YYYY-MM`, `POST /time-entries`, `PUT /time-entries/cell`, `POST /time-entries/bulk-upsert`, `/submit`, `/{id}/approve`, `/{id}/reject`, `/lock-period`.
- **Dashboard Analytics:** `GET /analytics/actual-vs-target`, `/utilization`, `/burn-curve`, `/billing-summary`, `/reconciliation-kpi`.
- **Invoices & Bank Rec:** CRUD `/invoices` + `/issue` + `/void`, `GET/POST /bank-accounts`, `POST /bank/imports` (202 Accepted), `GET /bank/transactions`, `GET /reconciliation/candidates/{txn_id}`, `POST /reconciliation/auto-match`, `POST /reconciliation/matches`, `POST /reconciliation/matches/{id}/unmatch`, `POST /bank/transactions/{id}/ignore`.
- **Exports & Audit:** `POST /exports` (`timesheet_xlsx`, `invoice_pdf`, `recon_pack_pdf`, `exec_summary_pdf`, `audit_csv`), `GET /exports/{job_id}`, `GET /audit-logs?verify_chain=true`.

---

## 7. Security, Compliance & Deployment

- **Auth & RBAC:** Argon2id passwords; EdDSA/RS256 access JWT (15m) + rotating refresh cookie (7d, `HttpOnly; Secure; SameSite=Lax`); CSRF double-submit header; **mandatory TOTP MFA** for `Admin`, `Finance`, and `Auditor`.
- **OWASP & Injection Protection:** Parameterized SQLAlchemy queries only; Pydantic `extra="forbid"`; CSV formula-injection prefixing (`'` before `=`, `+`, `-`, `@`, `\t`, `\r`); strict CSP/HSTS/`X-Frame-Options: DENY`.
- **HK PDPO (Cap. 486):** Minimal business PII (no HKID/DOB); Hong Kong hosting (`ap-east-1` / HK DC); 7-year financial/audit retention; DSAR export endpoint.
- **Docker Compose Local Dev Services:** `postgres` (`postgres:16-alpine`), `redis-cache`, `redis-core`, `api` (FastAPI), `worker` (ARQ), `web` (Vite), `minio` (S3), optional `otel-collector` / Prometheus / Grafana.
- **CI/CD Stages:** `ruff` + `mypy --strict` + `tsc --noEmit` → `bandit` + `pip-audit` + `npm audit` + `trivy` + `gitleaks` → `pytest` (`testcontainers` + `hypothesis`) → multi-stage Docker build + SBOM/Cosign → Alembic migrate → canary rollout + rollback.
