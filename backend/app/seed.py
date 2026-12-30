"""Idempotent demo seeder for Novus ProjectBill.

Seeds:
- Default User Groups: PM, SA, DR, SUP (Support)
- Sample Consultants & Stakeholders
- Clients & 6 Projects matching BRD §5.1 (October 2026: 1,314.0h actual / 1,415.0h effective target)
- Sample Dec 2026 Invoices (INV-2026-101..106) & Bank Accounts (HSBC HK, Hang Seng HK)
- Sample Bank Transactions from sample_data/hsbc_hangseng_dec2026.csv
"""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    BankAccount,
    BankTransaction,
    Client,
    Invoice,
    Project,
    TimeEntry,
    User,
    UserGroup,
)
from app.auth import hash_password
from app.services.audit import record_audit
from app.services.reconciliation import import_bank_csv


def ensure_default_credentials(db: Session) -> None:
    """Ensure an Admin login account and passwords for seeded demo users exist."""
    admin = db.execute(select(User).where(User.email == "admin@novus-hk.com")).scalar_one_or_none()
    if not admin:
        pm_group = db.execute(select(UserGroup).where(UserGroup.code == "PM")).scalar_one_or_none()
        db.add(User(
            email="admin@novus-hk.com",
            full_name="System Admin",
            password_hash=hash_password("Admin@2026"),
            role="admin",
            user_group_id=pm_group.id if pm_group else None,
            is_active=True,
        ))
        record_audit(db, "create", "user", "admin@novus-hk.com", "Provisioned default admin account", "System")
    elif not admin.password_hash:
        admin.password_hash = hash_password("Admin@2026")

    users = db.execute(select(User).where(User.password_hash.is_(None))).scalars().all()
    for u in users:
        u.password_hash = hash_password("User@2026")
    db.commit()


def seed_demo_data(db: Session) -> bool:
    if db.execute(select(UserGroup.id).limit(1)).scalar_one_or_none():
        ensure_default_credentials(db)
        return False

    # 1. User Groups (PM, SA, DR, Support)
    groups_data = [
        ("PM", "Project Manager", "Engagement delivery, governance & stakeholder management", Decimal("1800.00"), "#6366F1"),
        ("SA", "Solution Architect", "SAP functional design, enterprise architecture & CR specs", Decimal("2000.00"), "#10B981"),
        ("DR", "Developers", "Full-stack, SAP ABAP/BTP, POS/KDS & data engineering", Decimal("1500.00"), "#3B82F6"),
        ("SUP", "IT Support", "L1-L3 AMS, hypercare, incident response & store rollout support", Decimal("950.00"), "#F59E0B"),
    ]
    groups: dict[str, UserGroup] = {}
    for code, name, desc, rate, color in groups_data:
        g = UserGroup(code=code, name=name, description=desc, default_hourly_rate=rate, color_hex=color)
        db.add(g)
        db.flush()
        groups[code] = g

    # 2. Users
    users_data = [
        ("admin@novus-hk.com", "System Admin", "admin", "PM", "Admin@2026"),
        ("alex.chan@novus-hk.com", "Alex Chan", "pm", "PM", "User@2026"),
        ("mei.wong@novus-hk.com", "Mei Wong", "sa", "SA", "User@2026"),
        ("ken.lau@novus-hk.com", "Ken Lau", "dr", "DR", "User@2026"),
        ("sara.lam@novus-hk.com", "Sara Lam", "support", "SUP", "User@2026"),
    ]
    users: dict[str, User] = {}
    for email, full_name, role, gcode, raw_pw in users_data:
        u = User(
            email=email,
            full_name=full_name,
            password_hash=hash_password(raw_pw),
            role=role,
            user_group_id=groups[gcode].id,
        )
        db.add(u)
        db.flush()
        if gcode not in users or role != "admin":
            users[gcode] = u

    # 3. Clients
    clients_data = [
        ("TAMJAI", "TamJai International Co. Ltd.", "tamjai,samgor,marugame,yamagyu", "HKD", 30),
        ("APAC_RET", "APAC Retail Analytics Ltd.", "apac retail", "USD", 30),
        ("HARBOUR", "HarbourView Holdings Pte. Ltd.", "harbourview", "SGD", 30),
        ("METRO", "MetroStyle Apparel HK Ltd.", "metrostyle", "HKD", 30),
        ("GBLOG", "Greater Bay Logistics (SZ) Co.", "greater bay log,gblog", "CNY", 30),
        ("PCG", "Pacific Café Group", "pacific cafe", "HKD", 30),
    ]
    clients: dict[str, Client] = {}
    for code, name, aliases, curr, terms in clients_data:
        c = Client(code=code, legal_name=name, aliases=aliases, currency=curr, payment_terms_days=terms)
        db.add(c)
        db.flush()
        clients[code] = c

    # 4. Projects (BRD §5.1 — October 2026)
    projects_spec = [
        ("TJ-HK-POS26", "TamJai & SamGor HK — POS/KDS Modernization Ph.2", "TAMJAI", "TamJai / SamGor", "HK", "CAPEX", "fixed_bid",
         Decimal("400"), Decimal("400"), Decimal("40"), Decimal("0"),
         [("PM", 48, 0), ("SA", 96, 0), ("DR", 182, 28), ("SUP", 16, 0)]),
        ("TJ-GBA-LOY26", "TamJai GBA & SG — Unified Mobile Loyalty & CRM", "TAMJAI", "TamJai", "GBA/SG", "CAPEX", "tm_capped",
         Decimal("240"), Decimal("240"), Decimal("24"), Decimal("0"),
         [("PM", 24, 0), ("SA", 58, 6), ("DR", 128, 0), ("SUP", 12, 0)]),
        ("TJ-SLA-2026", "TamJai Multi-Brand — L2/L3 App & POS SLA", "TAMJAI", "Multi-Brand", "HK/SG/JP", "OPEX", "sla_retainer",
         Decimal("200"), Decimal("200"), Decimal("0"), Decimal("15"),
         [("PM", 14, 0), ("SA", 22, 0), ("DR", 40, 0), ("SUP", 148, 0)]),
        ("TJ-MS-CK26", "Marugame & Yamagyu — Central Kitchen ERP & 4-Store", "TAMJAI", "Marugame / Yamagyu", "HK", "CAPEX", "rollout_retainer",
         Decimal("160"), Decimal("160"), Decimal("16"), Decimal("0"),
         [("PM", 8, 12), ("SA", 38, 0), ("DR", 62, 0), ("SUP", 20, 0)]),
        ("TJ-JP-AU26", "TamJai Japan & Australia — Fiscal Compliance Patch", "TAMJAI", "TamJai", "JP/AU", "CAPEX", "fixed_bid",
         Decimal("100"), Decimal("100"), Decimal("10"), Decimal("0"),
         [("PM", 10, 0), ("SA", 20, 6), ("DR", 44, 0), ("SUP", 4, 0)]),
        ("APAC-PCG-26", "Pacific Café Group — Omnichannel Data Lake", "PCG", "PCG", "HK/APAC", "CAPEX", "tm_capped",
         Decimal("300"), Decimal("300"), Decimal("30"), Decimal("0"),
         [("PM", 32, 0), ("SA", 70, 14), ("DR", 142, 0), ("SUP", 10, 0)]),
    ]

    sample_remarks = {
        ("TJ-HK-POS26", "DR"): "Pilot deployment of KDS bump-bar sync at SamGor TST & Mong Kok (REF: UAT-204).",
        ("TJ-GBA-LOY26", "SA"): "WeChat Mini-Program coupon stacking API spec for Double-11 promo (CR-014 pending sign-off).",
        ("TJ-SLA-2026", "SUP"): "P1 Sat HK payment gateway timeout affecting 14 stores (INC-88412).",
        ("TJ-MS-CK26", "PM"): "Central-kitchen vendor API re-baseline session.",
    }

    base_day = date(2026, 10, 1)
    for code, name, ccode, brand, region, cc, model, cap, target, buf, rollover, role_splits in projects_spec:
        proj = Project(
            client_id=clients[ccode].id,
            code=code,
            name=name,
            brand_tag=brand,
            region_tag=region,
            cost_center=cc,
            billing_model=model,
            contracted_cap_hours=cap,
            operational_target_hours=target,
            contingency_buffer_hours=buf,
            rollover_in_hours=rollover,
            start_date=date(2026, 10, 1),
        )
        db.add(proj)
        db.flush()

        for role_code, bill_hrs, nonbill_hrs in role_splits:
            # Distribute hours cleanly across working dates of Oct 2026 (max 12h per cell, <=24h total)
            remaining_b = Decimal(str(bill_hrs))
            remaining_nb = Decimal(str(nonbill_hrs))
            day_idx = 0
            while remaining_b > 0:
                chunk = min(Decimal("8.00"), remaining_b)
                d = base_day + timedelta(days=day_idx)
                db.add(TimeEntry(
                    project_id=proj.id,
                    user_id=users[role_code].id,
                    user_group_id=groups[role_code].id,
                    work_date=d,
                    hours=chunk,
                    work_type="billable",
                    workstream_bucket="incident_sla" if code == "TJ-SLA-2026" else "rollout",
                    hourly_rate_snapshot=groups[role_code].default_hourly_rate,
                    remarks=sample_remarks.get((code, role_code), f"Planned {role_code} delivery work on {code}"),
                    status="approved",
                ))
                remaining_b -= chunk
                day_idx += 1
            while remaining_nb > 0:
                chunk = min(Decimal("8.00"), remaining_nb)
                d = base_day + timedelta(days=day_idx)
                db.add(TimeEntry(
                    project_id=proj.id,
                    user_id=users[role_code].id,
                    user_group_id=groups[role_code].id,
                    work_date=d,
                    hours=chunk,
                    work_type="non_billable_project",
                    workstream_bucket="internal_non_billable",
                    hourly_rate_snapshot=groups[role_code].default_hourly_rate,
                    remarks=f"Internal rework / buffer review for {code}",
                    status="approved",
                ))
                remaining_nb -= chunk
                day_idx += 1

    # 5. Bank Accounts & Invoices (BRD §5.2 — December 2026)
    bank_accounts = [
        ("HSBC-HK-001", "HSBC Hong Kong (HKD)", "****-8821", "HKD", "1010"),
        ("HSBC-HK-002", "HSBC Hong Kong (USD)", "****-8822", "USD", "1020"),
        ("HASE-HK-001", "Hang Seng Bank HK (HKD)", "****-4410", "HKD", "1030"),
        ("HSBC-HK-003", "HSBC Hong Kong (CNY)", "****-8823", "CNY", "1040"),
    ]
    for code, bname, masked, curr, gl in bank_accounts:
        db.add(BankAccount(code=code, bank_name=bname, account_no_masked=masked, currency=curr, gl_account_code=gl))

    invoices_spec = [
        ("INV-2026-101", "TAMJAI", "ERP/POS/Loyalty Rollout – Ph.2 M1", "T&M", date(2026, 11, 25), "HKD", Decimal("480000.00"), Decimal("1.000000")),
        ("INV-2026-102", "APAC_RET", "Retail Analytics Platform – Sprints 4–6", "T&M", date(2026, 11, 28), "USD", Decimal("35000.00"), Decimal("7.780000")),
        ("INV-2026-103", "TAMJAI", "ERP/POS/Loyalty Rollout – UAT Support", "Fixed", date(2026, 11, 30), "HKD", Decimal("320000.00"), Decimal("1.000000")),
        ("INV-2026-104", "HARBOUR", "Cloud Migration – AWS/SAP Assessment", "Fixed", date(2026, 12, 1), "SGD", Decimal("40000.00"), Decimal("5.820000")),
        ("INV-2026-105", "METRO", "S/4HANA Support Retainer (Dec 2026)", "Retainer", date(2026, 12, 2), "HKD", Decimal("120000.00"), Decimal("1.000000")),
        ("INV-2026-106", "GBLOG", "WMS–SAP Interface Build", "Fixed", date(2026, 12, 4), "CNY", Decimal("100000.00"), Decimal("1.075000")),
    ]
    for inv_no, ccode, pname, itype, idate, curr, amt, fx in invoices_spec:
        db.add(Invoice(
            invoice_no=inv_no,
            client_id=clients[ccode].id,
            project_name=pname,
            invoice_type=itype,
            issue_date=idate,
            due_date=idate + timedelta(days=30),
            currency=curr,
            total_amount=amt,
            booked_fx_rate=fx,
            status="issued",
        ))

    record_audit(db, "seed", "system", "demo-v1", "Seeded Novus ProjectBill Oct 2026 projects & Dec 2026 invoices", "System")
    db.commit()

    # Load sample CSV bank transactions if present
    csv_path = Path(__file__).resolve().parents[2] / "sample_data" / "hsbc_hangseng_dec2026.csv"
    if csv_path.exists():
        import_bank_csv(db, csv_path.name, csv_path.read_bytes(), uploaded_by="System Seeder")

    return True
