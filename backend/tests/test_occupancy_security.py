import datetime
from fastapi.testclient import TestClient
from app.main import app
from app.database.mysql import SessionLocal, init_sql_database
from app.services.occupancy_security_simulator import occupancy_security_simulator
from app.services.occupancy_engine import occupancy_engine

client = TestClient(app)


def _ensure_db_seeded():
    init_sql_database()
    db = SessionLocal()
    try:
        occupancy_security_simulator.seed_initial_data(db)
    finally:
        db.close()


def test_occupancy_stats_and_utilization():
    _ensure_db_seeded()
    res = client.get("/api/occupancy/stats?facility_id=all")
    assert res.status_code == 200
    data = res.json()
    assert data["total_rooms"] >= 16
    assert data["total_capacity"] > 0
    assert data["total_occupancy"] >= 0
    assert 0 <= data["occupancy_rate_pct"] <= 200
    assert data["overcrowded_rooms"] >= 1
    assert data["is_simulated"] is True

    util_res = client.get("/api/occupancy/utilization?facility_id=all")
    assert util_res.status_code == 200
    util = util_res.json()
    assert len(util["zone_distribution"]) >= 4
    assert len(util["overcrowded_rooms"]) >= 1
    assert len(util["underutilized_spaces"]) >= 1


def test_occupancy_heatmap_endpoint():
    _ensure_db_seeded()
    res = client.get("/api/occupancy/heatmap?facility_id=FAC-001")
    assert res.status_code == 200
    data = res.json()
    assert data["facility_id"] == "FAC-001"
    assert len(data["floors"]) >= 4
    first_room = data["floors"][0]["rooms"][0]
    assert "room_id" in first_room
    assert "utilization_pct" in first_room
    assert "level" in first_room


def test_occupancy_forecasting_accuracy_above_80_pct():
    _ensure_db_seeded()
    res = client.get("/api/occupancy/forecasts?facility_id=all&horizon_hours=24")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    metrics = data["evaluation_metrics"]
    assert metrics is not None
    assert metrics["accuracy_pct"] >= 80.0, f"Expected >= 80% accuracy, got {metrics['accuracy_pct']}%"
    assert len(data["hourly_forecast"]) == 24
    assert len(data["daily_forecast"]) == 7


def test_occupancy_agent_execution():
    _ensure_db_seeded()
    res = client.post("/api/occupancy/analyze", json={"facility_id": "all", "forecast_hours": 24})
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "COMPLETED"
    assert data["run_id"].startswith("OCC-")
    assert len(data["steps"]) == 6
    assert len(data["insights"]) >= 1
    assert data["forecast_metrics"]["accuracy_pct"] >= 80.0


def test_access_monitoring_workflow_authorized_and_unauthorized():
    _ensure_db_seeded()

    # 1. Authorized employee accessing Workspace
    ok_res = client.post("/api/security/access-events", json={
        "user_id": "USR-1003",
        "facility_id": "FAC-001",
        "location": "Open Workspace Alpha - Floor 2",
        "zone": "Workspace",
        "access_type": "ENTRY",
        "is_simulated": True
    })
    assert ok_res.status_code == 200
    ok_data = ok_res.json()
    assert ok_data["access_status"] == "ALLOWED"
    assert ok_data["security_event_generated"] is False

    # 2. Unauthorized employee attempting Server Room (Restricted Area Violation)
    deny_res = client.post("/api/security/access-events", json={
        "user_id": "USR-1007",
        "facility_id": "FAC-001",
        "location": "Core Server Room - Floor 3",
        "zone": "Server Room",
        "access_type": "ENTRY",
        "is_simulated": True
    })
    assert deny_res.status_code == 200
    deny_data = deny_res.json()
    assert deny_data["access_status"] == "DENIED"
    assert deny_data["security_event_generated"] is True
    assert deny_data["security_event"]["event_type"] == "RESTRICTED_AREA_VIOLATION"
    assert deny_data["security_event"]["severity"] in ("High", "Critical")

    # 3. Repeated failed attempts (3 times) -> Critical alert
    for _ in range(3):
        rep_res = client.post("/api/security/access-events", json={
            "user_id": "TEST-ROGUE-01",
            "facility_id": "FAC-002",
            "location": "Cleanroom Data Vault - Floor 2",
            "zone": "Server Room",
            "access_type": "BADGE_SCAN",
            "is_simulated": True
        })
        assert rep_res.status_code == 200
    rep_data = rep_res.json()
    assert rep_data["access_status"] == "DENIED"
    assert rep_data["security_event"]["event_type"] == "REPEATED_FAILED_ATTEMPTS"
    assert rep_data["security_event"]["severity"] == "Critical"


def test_security_agent_and_alert_lifecycle():
    _ensure_db_seeded()
    agent_res = client.post("/api/security/analyze", json={"facility_id": "all", "lookback_hours": 24})
    assert agent_res.status_code == 200
    agent_data = agent_res.json()
    assert agent_data["status"] == "COMPLETED"
    assert agent_data["run_id"].startswith("SEC-")
    assert len(agent_data["steps"]) == 4

    # Check alerts & acknowledge/resolve
    alerts_res = client.get("/api/security/alerts?facility_id=all")
    assert alerts_res.status_code == 200
    alerts = alerts_res.json()
    assert len(alerts) >= 1
    first_id = alerts[0]["event_id"]

    ack_res = client.post(f"/api/security/alerts/{first_id}/acknowledge")
    assert ack_res.status_code == 200
    assert ack_res.json()["status"] == "ACKNOWLEDGED"

    res_res = client.post(f"/api/security/alerts/{first_id}/resolve")
    assert res_res.status_code == 200
    assert res_res.json()["status"] == "RESOLVED"
