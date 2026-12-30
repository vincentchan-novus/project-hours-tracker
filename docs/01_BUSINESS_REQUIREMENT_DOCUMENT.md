# Novus ProjectBill — Business Requirement Document (BRD)

**Client / Organization:** Novus Consulting Limited (Hong Kong HQ; APAC Regional Operations)  
**Benchmark Client Archetype:** TamJai International Co. Limited (250+ stores across HK, GBA/Mainland China, SG, JP, AU, MY, PH; multi-brand: *TamJai Yunnan Mixian*, *TamJai SamGor Mixian*, *Marugame Seimen HK*, *Yakiniku Yamagyu*)  
**Document Version:** 1.0 (Finalized Pre-Implementation Baseline)  
**Date:** December 29, 2026  

---

## 1. Executive Summary

**ProjectBill** is an internal enterprise web application designed for **Novus Consulting Limited** to govern:
1. **Project Management for Actual Used Hours vs. Target Hours** with real-time burn-rate dashboards, contingency buffers, and executive charts.
2. **Monthly Billable Hours Calendar** enabling stakeholders across **Project Manager (PM)**, **Solution Architect (SA)**, **Developers (DR)**, and **IT Support (Support)** (with full User Group CRUD) to log daily hours, billable/non-billable classification, workstream tags, and remarks.
3. **End-to-End Billing & Bank Reconciliation** linking approved timesheets → client invoices → imported bank statements (HSBC HK, Hang Seng Bank HK) with automated 3-way matching, FX/fee tolerances, exception handling, and immutable audit trails.

---

## 2. Multi-Role AI Agent Council — Synthesis & Resolved Decisions

Three specialized AI agent councils convened across 12 distinct executive, domain, creative, and engineering roles to debate trade-offs and lock down requirements before implementation:

| Role | Primary Mandate | Key Contribution to Final Baseline |
|---|---|---|
| **CFO** | Unit economics, EBITDA, cash flow | Dual-line tracking (Baseline + Contingency), realization %, WIP/unbilled revenue |
| **Finance Controller** | HKFRS 15 / IFRS 15, close & audit | 3-tier work classification, 4-tier bank matching tolerances, period locking |
| **Sales & Marketing Director** | Client trust & change-order velocity | Hide internal contingency on client exports; 90% burn triggers CR drafting |
| **Film Producer** | Call-sheet cadence & buffers | Daily T+1 noon logging cut-off; locked 10%–15% contingency reserve |
| **Art Director & 3D/4D/5D Designer** | UX ergonomics & spatial KPIs | Dual dark/light theme, Z-depth KPI cards, 2D tabular grids, semantic color palette |
| **CEO of TamJai** | Executive sponsor governance | Brand/region tagging, zero billing surprises, 1-page board-ready summaries |
| **TamJai Industry Experts** | Multi-brand F&B IT operations | Peak-season freeze windows, CAPEX vs OPEX separation, L2/L3 SLA rollover |
| **Senior Project Manager (PM)** | Delivery & margin control | Approval state machine, role-level burn tracking, CR versioning |
| **Senior Backend / Frontend / DevOps / SecOps** | Architecture & compliance | FastAPI, React+Vite, PostgreSQL 16+, Dual Redis 7+, Argon2id/MFA, HK PDPO |

### Harmonized Council Decisions (`DEC-01` – `DEC-08`)

1. **`DEC-01` Four First-Class Billing Models:** Every project uses `FIXED_BID`, `TM_CAPPED`, `SLA_RETAINER`, or `ROLLOUT_RETAINER` with mandatory **Brand**, **Region**, and **Cost Center** tags.
2. **`DEC-02` Strict CAPEX vs. OPEX & 3-Tier Work Classification:** Every time entry stores:
   - **Work Type:** `BILLABLE` | `NON_BILLABLE_PROJECT` (rework/warranty — impacts project gross margin) | `INTERNAL_OVERHEAD` (pre-sales/training — excluded from project margin, hits EBITDA).
   - **Workstream Bucket:** `INCIDENT_SLA` | `SERVICE_REQUEST` | `ENHANCEMENT_CR` | `ROLLOUT` | `INTERNAL_NON_BILLABLE`.
3. **`DEC-03` Daily Entry Ergonomics & Validation:** Monthly calendar grid supports quick click/edit in **0.5h increments** (admin-configurable `0.25h` mode). Mandatory remark triggers when daily entry is `> 8.0h`, weekend/holiday/freeze-window, or `NON_BILLABLE_PROJECT` / `CHANGE_REQUEST`. Soft overtime warning at **`> 12.0h/day`** (requires 20+ char remark & PM review badge). Hard block at **`> 24.0h/day`** combined across all projects.
4. **`DEC-04` Three-Line Target Hours & Burn Alerts:** Admin configures **Contracted Cap**, **Operational Target**, and **Contingency Reserve** (locked internal buffer, hidden from client exports). Automated alerts fire at **75%** (Notice — PM), **90%** (Amber — PM + Sales + CFO, CR drafting), and **100%** (Red — Hard Gate requiring CR approval or CFO Margin Waiver).
5. **`DEC-05` Peak-Season Freeze Windows & Multipliers:** Admin defines freeze windows (e.g., CNY, Golden Week, Mid-Autumn) and regional public holidays (HK/GBA/SG/JP/AU). Logging inside a freeze window requires a **Ticket/Incident ID + Override Reason**. Optional rate multipliers (`1.0x` standard, `1.5x` after-hours/Sat, `2.0x` Sun/PH P1).
6. **`DEC-06` Soft Delete & 7-Year Immutability:** User groups, users, clients, and projects with historical activity **cannot be hard-deleted** (HTTP `409 Conflict` / Archive action). Financial and audit records are retained for **7 years** per Hong Kong Inland Revenue Ordinance s.51C.
7. **`DEC-07` Unbroken Audit Chain (Timesheet → Invoice → Bank Rec):** Only `APPROVED` billable entries can be swept into a draft invoice, transitioning them atomically to `LOCKED / INVOICED`. Post-lock corrections require a Finance-authorized **Credit/Debit Memo Adjustment** in the open accounting period.
8. **`DEC-08` Zero Decorative 3D Clutter:** Apply subtle spatial Z-depth, micro-motion progress rails, and elevated overview cards; keep calendars, CRUD tables, and bank reconciliation workbenches strictly **2D high-density grids** with monospace tabular numerals (`tabular-nums`).

---

## 3. Functional Requirements — Project Time Tracking & Billable Calendar

### 3.1 User Groups CRUD & RBAC
Seeded default user groups (fully CRUD-managed by Admin with Archive/Restore):
1. **PM** — Project Manager (default rate configurable, e.g., HKD 1,800/hr)
2. **SA** — Solution Architect / SAP Functional (e.g., HKD 2,000/hr)
3. **DR** — Developer / Technical / Data Engineer (e.g., HKD 1,500/hr)
4. **Support** — IT Support / AMS / L1–L3 Hypercare (e.g., HKD 950/hr)

**CRUD Capabilities:** Create group (`code`, `name`, `description`, `default_hourly_rate`, `color_hex`), Read/list with member counts, Update metadata/effective-dated rates, Soft-delete/Archive (blocked from hard delete if `>=1` time entry exists), Restore archived group, Assign/remove members with effective dates.

### 3.2 Monthly Billable Hours Calendar
- **Grid Structure:** Rows = `Project × User Group × Consultant`; Columns = calendar dates `1..31` (current month default, switchable to previous/next months). Weekends, regional public holidays, and freeze windows visually shaded.
- **Cell Data:** `hours`, `project_id`, `user_group_id`, `work_type`, `workstream_bucket`, `remarks`, `ticket_or_cr_ref`, `rate_multiplier`.
- **Heatmap Encoding:** `0h` (neutral), `0.5–4h` (light sage), `4.5–8h` (standard emerald/indigo), `8.5–12h` (amber), `>12h` (crimson outline + `OVERTIME_REVIEW` badge).
- **Bulk Operations:** Copy previous week, fill selected date range, quick-duplicate last remark, keyboard cell navigation (`Tab`/Arrows).
- **Timesheet State Machine:** `DRAFT` → `SUBMITTED` → `APPROVED` → `LOCKED / INVOICED` (or `REJECTED` → `DRAFT` with mandatory rejection reason).

### 3.3 Admin Target Hours & Change Request (CR) Versioning
- Admin configures monthly and total project target hours **overall and per User Group** (`PM`, `SA`, `DR`, `Support`).
- Modifying target hours mid-project **never overwrites** original baseline: requires Change Reason (`CLIENT_CR`, `SCOPE_REDUCTION`, `ROLLOVER_ADJUSTMENT`, `INTERNAL_REBASELINE`), optional `CR_ID` + attachment, and creates an immutable `project_target_history` version record.
- **SLA Retainer Rollover Engine:** Supports monthly pool (e.g., `200h/mo`), max rollover cap (e.g., `10% = 20h`), **FIFO consumption** (prior-month rollover consumed first), expiry after 1 month (`EXPIRED_ROLLOVER`), and overflow handling (`Auto-stop`, `Bill as T&M with approval`, or `Borrow from next month`).

### 3.4 Dashboard KPIs & Charts
| Metric / Visual | Exact Formula | Chart / Display |
|---|---|---|
| **Current Used / Target Hours** | `SUM(Billable + Non-Billable Proj Hrs) / Operational Target Hrs` | Z-depth KPI card + segmented progress rail |
| **Consumed Hours by Project** | Grouped by `Project`, stacked by `Billable / Non-Billable` or `PM / SA / DR / Support` | ECharts stacked horizontal bar + Target marker line |
| **Burn-Up S-Curve** | Cumulative actual hours vs. planned baseline vs. 75/90/100% threshold lines | ECharts area/line chart with milestone markers |
| **Billable Utilization %** | `Billable Hrs / Standard Available Hrs (excl. holidays & leave)` | KPI card with role benchmark comparison |
| **Realization Rate %** | `Invoiced Billable Hrs / Total Actual Project Hrs × 100` | KPI card + variance indicator |
| **Estimate at Completion (EAC)** | `Actual Hrs + Remaining Estimated Hrs` (`VAC = Target − EAC`) | Project health table column |
| **WIP / Unbilled Revenue** | `Approved Billable Hrs (Uninvoiced) × Contract Bill Rate` | Indigo KPI card + aging (`0–30`, `31–60`, `>60d`) |
| **Executive 1-Click Export** | Brand/region filtered summary (hiding internal contingency/cost) | Board-ready PDF & CSV/XLSX export |

---

## 4. Functional Requirements — Bank Reconciliation Module

### 4.1 Supported Statement Formats & Idempotency
- **Formats:** CSV (HSBC HK HSBCnet, Hang Seng Bank HK Business e-Banking), **MT940**, **CAMT.053 (ISO 20022 XML)**, and **OFX**.
- **Deduplication Guard:** File-level `SHA-256` hash (`file_hash`) blocks duplicate uploads; row-level deterministic fingerprint (`txn_hash`) blocks overlapping statement lines while preserving legitimate identical same-day charges via `occurrence_index`.
- **Precision:** Strict `Decimal` / integer minor-unit arithmetic (`NUMERIC(14,2)`). **No floating-point math anywhere.**

### 4.2 Four-Tier Matching Engine (Bank Statement ↔ Client Invoice/AR ↔ Payment Receipt)
1. **Tier 1 — Exact Match (`AUTO_MATCHED`):** Invoice ref regex (`INV-\d{4}-\d{3,6}`), same currency, exact amount match (`|Δ| == 0.00`), counterparty match ≥ 80%.
2. **Tier 2 — Fee-Adjusted Match (`AUTO_MATCHED_WITH_FEE`):** Same currency, invoice ref match, shortfall within configurable bank-fee cap → splits cash received + GL `6210 Bank Charges`.
3. **Tier 3 — FX-Adjusted Match (`FX_MATCHED`):** Cross-currency settlement within tolerance → posts bank settlement rate, clears AR at booked rate, posts difference to GL `7110 Realized FX Gain/(Loss)`.
4. **Tier 4 — Exception Queue & Subset-Sum (`1:N` / `N:1`):**
   - `PARTIAL_MATCH`: Short-payment exceeding fee tolerance (retention/dispute); leaves residual open in AR.
   - `SUSPENSE_UNALLOCATED`: Missing invoice ref / unknown remitter; posts to GL `2190 Suspense` (**5-business-day SLA**, escalated to CFO at >10 days).
   - `OVERPAYMENT_CREDIT`: Creates unapplied AR credit (`2180 Customer Credits`).
   - `REVERSED_CHARGEBACK`: Returned e-Cheque / reversal linking to original receipt; re-opens AR, logs return fee, alerts Sales/CFO.
   - **Multi-Invoice Subset-Sum Matcher:** Suggests top-3 combinations (`N ≤ 20` open invoices) for lump-sum wire settlements.

### 4.3 Configurable Tolerance Thresholds (Controller Policy Table)
| Rule | HKD | USD | SGD | CNY | Within Cap | Exceeds Cap |
|---|---:|---:|---:|---:|---|---|
| **Bank Fee / Shortfall** | `≤ 500.00` | `≤ 65.00` | `≤ 85.00` | `≤ 450.00` | Auto-post GL `6210` | Route to `PARTIAL_MATCH` |
| **Rounding Difference** | `≤ 1.00` | `≤ 0.20` | `≤ 0.20` | `≤ 1.00` | Auto-post GL `6290` | Manual review |
| **Cross-Currency FX Variance** | `≤ 1.0%` | `≤ 1.0%` | `≤ 1.0%` | `≤ 1.0%` | Auto-post GL `7110` | `1.0–2.0%` soft flag; `>2.0%` hard hold |

### 4.4 Month-End Lock & Close Checklist
Period close (`YYYY-MM`) is blocked until:
- Closing balance ties out (`Opening + CR − DR == Closing`).
- `0` unresolved duplicate/corrupt import alerts.
- Finance Controller + CFO maker-checker sign-off on any open suspense items.
- Locked periods are **reversal-only** (no backdated edits or deletions).

---

## 5. Sample Datasets for Study, Review & Seeding

### 5.1 Sample Projects & Monthly Hours (October 2026 Portfolio Snapshot)

| Code | Project Name (Brand / Region) | Billing Model | Target (h) | PM | SA | DR | Support | Actual (h) | Billable (h) | Non-Bill (h) | Burn % | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `TJ-HK-POS26` | TamJai & SamGor HK — POS/KDS Modernization Ph.2 | Fixed-Bid + CR | 400.0 | 48.0 | 96.0 | 210.0 | 16.0 | 370.0 | 342.0 | 28.0 | **85.5%** | 🟡 75%+ |
| `TJ-GBA-LOY26` | TamJai GBA & SG — Unified Mobile Loyalty & CRM | T&M (Capped) | 240.0 | 24.0 | 64.0 | 128.0 | 12.0 | 228.0 | 222.0 | 6.0 | **92.5%** | 🟠 90% Amber |
| `TJ-SLA-2026` | TamJai Multi-Brand — L2/L3 App & POS SLA | SLA Retainer* | 200.0* | 14.0 | 22.0 | 40.0 | 148.0 | 224.0 | 224.0 | 0.0 | **104.2%** | 🔴 Overflow |
| `TJ-MS-CK26` | Marugame & Yamagyu — Central Kitchen ERP & 4-Store | Rollout Retainer | 160.0 | 20.0 | 38.0 | 62.0 | 20.0 | 140.0 | 128.0 | 12.0 | **80.0%** | 🟡 75%+ |
| `TJ-JP-AU26` | TamJai Japan & Australia — Fiscal Compliance Patch | Fixed-Bid (CR) | 100.0 | 10.0 | 26.0 | 44.0 | 4.0 | 84.0 | 78.0 | 6.0 | **78.0%** | 🟡 75%+ |
| `APAC-PCG-26` | Pacific Café Group — Omnichannel Data Lake | T&M (Bi-weekly) | 300.0 | 32.0 | 84.0 | 142.0 | 10.0 | 268.0 | 254.0 | 14.0 | **84.7%** | 🟡 75%+ |
| **TOTAL** | **Portfolio Monthly Total** | — | **1,400.0*** | **148.0** | **330.0** | **626.0** | **210.0** | **1,314.0** | **1,248.0** | **66.0** | **88.2%** | **Realization: 95.0%** |

*\*`TJ-SLA-2026`: 200.0h base + 15.0h FIFO rollover from Sep 2026 = 215.0h effective pool (`224.0 / 215.0 = 104.2%`). Portfolio effective target = 1,415.0h.*

### 5.2 Sample Bank Reconciliation — Issued Invoices (December 2026)
**FX Spot Reference:** `1 USD = 7.7800 HKD` | `1 SGD = 5.8200 HKD` | `1 CNY = 1.0750 HKD`

| Invoice No. | Client | Project | Curr. | Invoice Amt | Booked Rate | HKD Equiv. |
|---|---|---|---|---:|---:|---:|
| `INV-2026-101` | TamJai International Co. Ltd. | ERP/POS/Loyalty Rollout – Ph.2 M1 | HKD | 480,000.00 | 1.0000 | 480,000.00 |
| `INV-2026-102` | APAC Retail Analytics Ltd. | Retail Analytics Platform – Sprints 4–6 | USD | 35,000.00 | 7.7800 | 272,300.00 |
| `INV-2026-103` | TamJai International Co. Ltd. | ERP/POS/Loyalty Rollout – UAT Support | HKD | 320,000.00 | 1.0000 | 320,000.00 |
| `INV-2026-104` | HarbourView Holdings Pte. Ltd. | Cloud Migration – AWS/SAP Assessment | SGD | 40,000.00 | 5.8200 | 232,800.00 |
| `INV-2026-105` | MetroStyle Apparel HK Ltd. | S/4HANA Support Retainer (Dec 2026) | HKD | 120,000.00 | 1.0000 | 120,000.00 |
| `INV-2026-106` | Greater Bay Logistics (SZ) Co. | WMS–SAP Interface Build | CNY | 100,000.00 | 1.0750 | 107,500.00 |

### 5.3 Sample Bank Statement Lines & Expected 3-Way Resolutions

| Line ID | Bank / Account | Value Date | Channel | Ref | Dir | Curr. | Amt | Test Case | Expected Status | GL / Action |
|---|---|---|---|---|---|---|---:|---|---|---|
| `STMT-001` | HSBC HK (`HKD`) | 2026-12-03 | CHATS | `HSBCHK20261203-00419` | CR | HKD | 480,000.00 | Exact match | `AUTO_MATCHED` | Clears `INV-2026-101` (Open AR: 0.00) |
| `STMT-002` | HSBC HK (`HKD`) | 2026-12-03 | CHATS | `HSBCHK20261203-00419` | CR | HKD | 480,000.00 | Duplicate row | `BLOCKED_DUPLICATE` | Ignored; audit retained |
| `STMT-003` | HSBC HK (`USD`) | 2026-12-07 | SWIFT | `SWIFT-20261207-8812` | CR | USD | 34,945.00 | SWIFT fee `-USD 55` | `AUTO_MATCHED_WITH_FEE` | Dr `6210` HKD 427.90; clears `INV-2026-102` |
| `STMT-004` | Hang Seng (`HKD`) | 2026-12-10 | FPS | `HASE20261210-3301` | CR | HKD | 256,000.00 | 80% partial (20% holdback) | `PARTIAL_MATCH` | `INV-2026-103` Open AR: **HKD 64,000.00** |
| `STMT-005` | Hang Seng (`HKD`) | 2026-12-11 | E-CHQ | `ECHQ-20261211-0092` | CR | HKD | 120,000.00 | Deposit pre-return | `MATCHED_THEN_REVERSED` | Linked to `STMT-007` |
| `STMT-006` | HSBC HK (`HKD`) | 2026-12-14 | SWIFT | `SWIFT-20261214-5104` | CR | HKD | 234,000.00 | FX `SGD 40k @ 5.8500` | `FX_MATCHED` | Cr `7110 FX Gain` HKD 1,200.00 (+0.52%) |
| `STMT-007` | Hang Seng (`HKD`) | 2026-12-16 | E-CHQ | `RTN-ECHQ-20261216-0092` | DR | HKD | -120,000.00 | Returned e-Cheque | `REVERSED_CHARGEBACK` | Re-opens `INV-2026-105` (AR: **HKD 120,000.00**) |
| `STMT-008` | Hang Seng (`HKD`) | 2026-12-16 | FEE | `FEE-20261216-0092` | DR | HKD | -150.00 | Return handling fee | `BANK_FEE_LINKED` | Dr `6210` HKD 150.00 |
| `STMT-009` | Hang Seng (`HKD`) | 2026-12-18 | FPS | `HASE20261218-7741` | CR | HKD | 85,000.00 | Unknown remitter | `SUSPENSE_UNALLOCATED` | Cr `2190 Suspense` (**5-day SLA**) |
| `STMT-010` | HSBC HK (`CNY`) | 2026-12-21 | SWIFT | `CIPS-20261221-1182` | CR | CNY | 99,985.00 | CNY fee `-CNY 15` | `AUTO_MATCHED_WITH_FEE` | Dr `6210` HKD 16.13; clears `INV-2026-106` |

---

## 6. Testable Acceptance Criteria Summary

- **AC-01 Daily Hours Thresholds:** `>12.0h–24.0h/day` warns + requires 20+ char remark + flags `OVERTIME_REVIEW`; `>24.0h/day` returns HTTP `422` hard block.
- **AC-02 User Group Delete Guard:** Hard-deleting a group with `>=1` time entry returns HTTP `409 Conflict` and offers Archive/Deactivate.
- **AC-03 Mid-Project Target Change:** Creates immutable `project_target_history` version record; preserves original contracted cap.
- **AC-04 Locked Period Protection:** Direct create/edit/delete in `LOCKED`/`INVOICED` months blocked for Consultant & PM; only Finance Credit/Debit Memo adjustment allowed.
- **AC-05 Mid-Month Rate Change:** Historical entries remain pinned to the rate version effective on `work_date`.
- **AC-06 SLA FIFO Rollover:** Prior-month rollover consumed first; expires cleanly at month-end; overflow triggers `RED_OVERFLOW` alert.
- **AC-07 Bank Fee / Partial / Reversal:** Handles 1:1, 1:N, N:1, fee write-offs, FX gain/loss, partial AR balances, duplicate blocking, and returned-cheque reversals with full hash-chained audit trail.
