from fastapi.testclient import TestClient
from app.main import app
from app.database.mysql import SessionLocal, init_sql_database
from app.database.models import CostOptimizationRecommendation
from app.services.cost_optimization_engine import cost_optimization_engine
from app.services.facility_intelligence_engine import facility_intelligence_engine

client = TestClient(app)


def test_financial_roi_and_payback_with_zero_and_missing_inputs():
    # Normal calculation
    annual, roi, payback = cost_optimization_engine.calculate_financial_metrics(500.0, 2000.0)
    assert annual == 6000.0
    assert roi == 200.0
    assert payback == 4.0

    # Zero implementation cost -> ROI and payback safely None
    annual_z, roi_z, payback_z = cost_optimization_engine.calculate_financial_metrics(300.0, 0.0)
    assert annual_z == 3600.0
    assert roi_z is None
    assert payback_z is None

    # Missing implementation cost & zero savings -> no division errors
    annual_m, roi_m, payback_m = cost_optimization_engine.calculate_financial_metrics(0.0, None)
    assert annual_m == 0.0
    assert roi_m is None
    assert payback_m is None

    # Zero monthly savings with positive implementation cost -> payback None
    annual_p, roi_p, payback_p = cost_optimization_engine.calculate_financial_metrics(0.0, 1000.0)
    assert annual_p == 0.0
    assert roi_p == -100.0
    assert payback_p is None


def test_cost_optimization_agent_and_duplicate_prevention():
    res1 = client.post("/api/cost-optimization/run", json={"facility_id": "all", "days": 30})
    assert res1.status_code == 200
    d1 = res1.json()
    assert d1["status"] == "COMPLETED"
    assert d1["run_id"].startswith("COST-")
    assert len(d1["steps"]) == 10
    assert len(d1["recommendations"]) >= 1

    db = SessionLocal()
    try:
        count_after_first = db.query(CostOptimizationRecommendation).count()
    finally:
        db.close()

    # Running a second time must NOT duplicate active recommendations
    res2 = client.post("/api/cost-optimization/run", json={"facility_id": "all", "days": 30})
    assert res2.status_code == 200
    d2 = res2.json()
    assert d2["created_count"] == 0

    db = SessionLocal()
    try:
        count_after_second = db.query(CostOptimizationRecommendation).count()
        assert count_after_second == count_after_first
    finally:
        db.close()


def test_recommendation_lifecycle_approval_and_actual_savings():
    recs_res = client.get("/api/cost-optimization/recommendations?facility_id=all")
    assert recs_res.status_code == 200
    recs = recs_res.json()
    assert len(recs) >= 1
    rec_id = recs[0]["recommendation_id"]

    # Approve recommendation
    upd1 = client.patch(f"/api/cost-optimization/recommendations/{rec_id}", json={
        "status": "APPROVED",
        "responsible_person": "Aarav Sharma",
        "actor": "Executive Lead",
        "notes": "Approved for Q4 rollout"
    })
    assert upd1.status_code == 200
    assert upd1.json()["status"] == "APPROVED"
    assert upd1.json()["approved_at"] is not None
    assert upd1.json()["actual_monthly_savings"] is None  # Estimated not treated as actual

    # Complete and record measured actual savings
    upd2 = client.patch(f"/api/cost-optimization/recommendations/{rec_id}", json={
        "status": "COMPLETED",
        "actual_monthly_savings": 410.5,
        "notes": "Verified via sub-meter after 30 days"
    })
    assert upd2.status_code == 200
    data2 = upd2.json()
    assert data2["status"] == "COMPLETED"
    assert data2["actual_monthly_savings"] == 410.5
    assert data2["completed_at"] is not None
    assert len(data2["history"]) >= 2


def test_facility_health_scores_and_missing_data_honesty():
    res = client.get("/api/intelligence/health-scores")
    assert res.status_code == 200
    data = res.json()
    assert data["overall_portfolio_score"] > 0
    fac_ids = [f["facility_id"] for f in data["facilities"]]
    assert "FAC-001" in fac_ids
    assert "FAC-002" in fac_ids

    # Verify missing data is NOT treated as 100.0
    db = SessionLocal()
    try:
        missing_score = facility_intelligence_engine.compute_facility_health(db, "NON-EXISTENT-FAC", persist=False)
        assert missing_score["overall_score"] == 50.0
        assert missing_score["has_missing_data"] is True
        assert len(missing_score["missing_data_flags"]) == 4
    finally:
        db.close()


def test_cross_agent_orchestration_all_and_partial_failure(monkeypatch):
    # Test selected agents run
    sel_res = client.post("/api/orchestration/run", json={
        "facility_id": "FAC-001",
        "selected_agents": ["occupancy", "security", "cost_optimization"]
    })
    assert sel_res.status_code == 200
    sel_data = sel_res.json()
    assert sel_data["status"] == "COMPLETED"
    assert sel_data["run_id"].startswith("ORCH-")
    assert len(sel_data["agent_results"]) == 3

    # Test partial failure isolation: one agent fails, others still succeed
    def _broken_energy(*args, **kwargs):
        raise RuntimeError("Simulated energy agent timeout")

    monkeypatch.setattr("app.agents.facility_orchestrator.execute_energy_agent", _broken_energy)
    part_res = client.post("/api/orchestration/run", json={
        "facility_id": "FAC-002",
        "selected_agents": ["energy", "security"]
    })
    assert part_res.status_code == 200
    part_data = part_res.json()
    assert part_data["status"] == "PARTIAL_SUCCESS"
    statuses = {r["agent_name"]: r["status"] for r in part_data["agent_results"]}
    assert statuses["energy"] == "FAILED"
    assert statuses["security"] == "SUCCESS"

    # Check orchestration history
    hist_res = client.get("/api/orchestration/history")
    assert hist_res.status_code == 200
    assert hist_res.json()["total_runs"] >= 2


def test_facility_reports_generation_csv_and_pdf_export():
    gen_res = client.post("/api/reports/generate", json={
        "facility_id": "FAC-001",
        "report_category": "executive_summary",
        "start_date": "2026-11-01",
        "end_date": "2026-12-01"
    })
    assert gen_res.status_code == 200
    rpt = gen_res.json()
    rid = rpt["report_id"]
    assert rid.startswith("RPT-")

    # CSV download
    csv_res = client.get(f"/api/reports/{rid}/download?format=csv")
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "Agentic FacilityOps AI Platform" in csv_res.text

    # PDF download
    pdf_res = client.get(f"/api/reports/{rid}/download?format=pdf")
    assert pdf_res.status_code == 200
    assert "application/pdf" in pdf_res.headers["content-type"]
    assert pdf_res.content[:4] == b"%PDF"
