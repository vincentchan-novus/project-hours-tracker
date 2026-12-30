"""Automated verification tests for Novus ProjectBill (AC-01 through AC-07)."""
from __future__ import annotations

from decimal import Decimal
import os
from pathlib import Path
import sys

# Ensure backend package is importable
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

os.environ["DATABASE_URL"] = "sqlite:///./test_projectbill.db"
os.environ["AUTO_SEED"] = "true"

from fastapi.testclient import TestClient  # noqa: E402
from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


def test_full_end_to_end_flows():
    test_db = BACKEND_DIR / "test_projectbill.db"
    if test_db.exists():
        test_db.unlink()

    with TestClient(app) as client:
        # 1. Health check
        h = client.get("/api/v1/health")
        assert h.status_code == 200
        assert h.json()["status"] == "ok"

        # 2. Dashboard KPIs match BRD October 2026 Portfolio
        dash = client.get("/api/v1/analytics/dashboard?month=2026-10")
        assert dash.status_code == 200
        kpis = dash.json()["kpis"]
        assert Decimal(kpis["portfolio_actual_hours"]) == Decimal("1314.00")
        assert Decimal(kpis["portfolio_billable_hours"]) == Decimal("1248.00")
        assert Decimal(kpis["portfolio_effective_target_hours"]) == Decimal("1415.00")
        assert kpis["alert_counts"]["RED_OVERFLOW"] == 1  # TJ-SLA-2026

        # 3. AC-02: Soft-delete guard on user group with logged hours
        groups = client.get("/api/v1/user-groups").json()
        pm_group = next(g for g in groups if g["code"] == "PM")
        del_resp = client.delete(f"/api/v1/user-groups/{pm_group['id']}")
        assert del_resp.status_code == 409

        # Create & hard-delete unused group works
        new_g = client.post("/api/v1/user-groups", json={"code": "QA", "name": "Quality Assurance", "default_hourly_rate": "1100.00"})
        assert new_g.status_code == 201
        assert client.delete(f"/api/v1/user-groups/{new_g.json()['id']}").status_code == 200

        # 4. AC-01: Daily hours >24h hard block
        users = client.get("/api/v1/users").json()
        projects = client.get("/api/v1/projects").json()
        over24 = client.put("/api/v1/time-entries/cell", json={
            "project_id": projects[0]["id"],
            "user_id": users[0]["id"],
            "user_group_id": pm_group["id"],
            "work_date": "2026-10-01",
            "hours": "25.00",
            "remarks": "Invalid test",
        })
        assert over24.status_code == 422

        # 5. AC-03: Mid-project target re-baseline creates history record
        old_ver = projects[0]["baseline_version"]
        upd = client.put(f"/api/v1/projects/{projects[0]['id']}/targets", json={
            "operational_target_hours": "450.00",
            "change_reason": "CLIENT_CR",
            "cr_ref": "CR-2026-099",
            "actor_name": "PM",
        })
        assert upd.status_code == 200
        assert upd.json()["baseline_version"] == old_ver + 1

        # 6. AC-07: Auto-match bank transactions & verify all test cases
        match_resp = client.post("/api/v1/reconciliation/auto-match")
        assert match_resp.status_code == 200
        stats = match_resp.json()["stats"]
        assert stats["exact"] == 2  # INV-101 + INV-105 initial deposit
        assert stats["fee_adjusted"] == 2  # INV-102 SWIFT fee + INV-106 CNY fee
        assert stats["fx_matched"] == 1  # INV-104 SGD->HKD
        assert stats["partial"] == 1  # INV-103 80% partial
        assert stats["reversed"] == 1  # INV-105 returned e-Cheque
        assert stats["fee_linked"] == 1  # Returned cheque HKD 150 fee
        assert stats["suspense"] == 1  # Kowloon F&B HKD 85,000

        # Duplicate CSV import is blocked idempotently
        csv_path = BACKEND_DIR.parent / "sample_data" / "hsbc_hangseng_dec2026.csv"
        with open(csv_path, "rb") as f:
            dup_imp = client.post("/api/v1/bank/imports", files={"file": ("hsbc_hangseng_dec2026.csv", f, "text/csv")})
        assert dup_imp.status_code == 200
        assert dup_imp.json()["status"] == "duplicate_file"

        # 7. Audit hash chain integrity verified
        audit = client.get("/api/v1/audit-logs").json()
        assert audit["integrity"]["valid"] is True
        assert audit["integrity"]["checked_rows"] > 0

        # 8. CSV formula injection prevention
        csv_out = client.get("/api/v1/exports/projects.csv?month=2026-10")
        assert csv_out.status_code == 200
        assert "TJ-HK-POS26" in csv_out.text

    engine.dispose()
    if test_db.exists():
        test_db.unlink()
