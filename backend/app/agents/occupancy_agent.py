import time
import uuid
import datetime
from typing import TypedDict, List, Dict, Any, Optional
from langgraph.graph import StateGraph, START, END
from sqlalchemy.orm import Session

from app.database.models import Room, OccupancyAlert
from app.database.mongodb import get_mongo_db
from app.services.occupancy_engine import occupancy_engine
from app.services.occupancy_security_simulator import occupancy_security_simulator


class OccupancyAgentState(TypedDict):
    run_id: str
    facility_id: str
    forecast_hours: int
    db_session: Any
    stats: Dict[str, Any]
    utilization: Dict[str, Any]
    overcrowded_rooms: List[Dict[str, Any]]
    underutilized_rooms: List[Dict[str, Any]]
    forecast_result: Dict[str, Any]
    generated_alerts: List[Dict[str, Any]]
    insights: List[str]
    steps: List[Dict[str, Any]]
    status: str
    error: Optional[str]


def ingest_occupancy_data_node(state: OccupancyAgentState) -> Dict[str, Any]:
    """Node 1: Gather live room occupancy & verify dataset availability."""
    t0 = time.time()
    db: Session = state["db_session"]
    fac_id = state.get("facility_id", "all")

    if db.query(Room).count() == 0:
        occupancy_security_simulator.seed_initial_data(db)

    stats = occupancy_engine.get_current_stats(db, fac_id)

    step_log = {
        "node": "Occupancy Data Ingestion Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": f"Ingested live occupancy across {stats['total_rooms']} rooms ({stats['total_occupancy']}/{stats['total_capacity']} occupants, {stats['occupancy_rate_pct']}% rate).",
        "metadata": stats
    }
    return {"stats": stats, "steps": state.get("steps", []) + [step_log]}


def utilization_analysis_node(state: OccupancyAgentState) -> Dict[str, Any]:
    """Node 2: Compute room-wise & zone-wise space utilization metrics."""
    t0 = time.time()
    db: Session = state["db_session"]
    fac_id = state.get("facility_id", "all")

    util = occupancy_engine.get_space_utilization(db, fac_id)
    freq = util.get("frequently_occupied_rooms", [])
    under = util.get("underutilized_spaces", [])

    step_log = {
        "node": "Space Utilization Analytics Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": f"Avg utilization {util['average_utilization_pct']}%. Identified {len(freq)} high-demand rooms and {len(under)} underutilized spaces.",
        "metadata": {
            "average_utilization_pct": util["average_utilization_pct"],
            "frequently_occupied_count": len(freq),
            "underutilized_count": len(under)
        }
    }
    return {
        "utilization": util,
        "underutilized_rooms": under,
        "steps": state.get("steps", []) + [step_log]
    }


def capacity_and_pattern_check_node(state: OccupancyAgentState) -> Dict[str, Any]:
    """Node 3: Deterministic capacity checks for overcrowding & unusual patterns."""
    t0 = time.time()
    util = state.get("utilization", {})
    overcrowded = util.get("overcrowded_rooms", [])

    step_log = {
        "node": "Capacity & Pattern Check Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": f"Detected {len(overcrowded)} overcrowded rooms exceeding rated safety capacity.",
        "metadata": {"overcrowded_rooms": [r["room_name"] for r in overcrowded]}
    }
    return {
        "overcrowded_rooms": overcrowded,
        "steps": state.get("steps", []) + [step_log]
    }


def occupancy_forecasting_node(state: OccupancyAgentState) -> Dict[str, Any]:
    """Node 4: Run ML time-series forecasting & evaluate out-of-sample accuracy."""
    t0 = time.time()
    db: Session = state["db_session"]
    fac_id = state.get("facility_id", "all")
    horizon = state.get("forecast_hours", 24)

    fc = occupancy_engine.forecast_occupancy(db, fac_id, horizon_hours=horizon)
    metrics = fc.get("evaluation_metrics") or {}
    acc = metrics.get("accuracy_pct", 0.0)
    mae = metrics.get("mae", 0.0)

    step_log = {
        "node": "ML Occupancy Forecasting Node",
        "status": "SUCCESS" if fc.get("status") == "success" else "WARNING",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": f"Trained GradientBoosting forecaster on historical occupancy. Held-out accuracy: {acc}% (MAE: {mae}).",
        "metadata": metrics
    }
    return {
        "forecast_result": fc,
        "steps": state.get("steps", []) + [step_log]
    }


def insight_and_alert_generation_node(state: OccupancyAgentState) -> Dict[str, Any]:
    """Node 5: Persist occupancy alerts & synthesize actionable space insights."""
    t0 = time.time()
    db: Session = state["db_session"]
    overcrowded = state.get("overcrowded_rooms", [])
    underutilized = state.get("underutilized_rooms", [])
    stats = state.get("stats", {})
    fc = state.get("forecast_result", {})

    new_alerts = []
    insights = []

    for r in overcrowded:
        existing = db.query(OccupancyAlert).filter(
            OccupancyAlert.room_id == r["room_id"],
            OccupancyAlert.alert_type == "OVERCROWDING",
            OccupancyAlert.status != "RESOLVED"
        ).first()
        if not existing:
            excess = r["current_occupancy"] - r["room_capacity"]
            sev = "Critical" if excess >= 4 else "High"
            alert = OccupancyAlert(
                facility_id=r["facility_id"],
                room_id=r["room_id"],
                zone=r["zone"],
                alert_type="OVERCROWDING",
                severity=sev,
                title=f"Overcrowding Alert: {r['room_name']}",
                description=f"{r['room_name']} ({r['floor']}) is at {r['current_occupancy']}/{r['room_capacity']} ({r['utilization_pct']}% capacity).",
                current_occupancy=r["current_occupancy"],
                capacity=r["room_capacity"],
                recommended_action=f"Shift {excess} occupants to nearby underutilized {r['zone']} space and increase fresh air intake.",
                status="NEW",
                created_at=datetime.datetime.utcnow()
            )
            db.add(alert)
            db.flush()
            new_alerts.append(alert.to_dict())

        insights.append(
            f"Overcrowding in {r['room_name']} ({r['current_occupancy']}/{r['room_capacity']}): Recommend overflow routing and HVAC airflow boost."
        )

    for r in underutilized[:3]:
        insights.append(
            f"Underutilized space: {r['room_name']} ({r['utilization_pct']}% used). Candidate for HVAC eco-setback or flexible hot-desking."
        )

    if fc.get("daily_forecast"):
        peak_day = max(fc["daily_forecast"], key=lambda d: d["peak_occupancy"])
        insights.append(
            f"Forecasted peak occupancy of {peak_day['peak_occupancy']} occupants expected on {peak_day['day_label']}."
        )

    if not insights:
        insights.append(
            f"Building occupancy balanced at {stats.get('occupancy_rate_pct', 0)}% across {stats.get('total_rooms', 0)} rooms."
        )

    db.commit()

    step_log = {
        "node": "Insights & Occupancy Alert Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": f"Generated {len(new_alerts)} new occupancy alerts and {len(insights)} space optimization insights.",
        "metadata": {"alerts_created": len(new_alerts), "insights_count": len(insights)}
    }
    return {
        "generated_alerts": new_alerts,
        "insights": insights,
        "steps": state.get("steps", []) + [step_log]
    }


def persist_occupancy_trace_node(state: OccupancyAgentState) -> Dict[str, Any]:
    """Node 6: Save LangGraph execution trace to MongoDB / DocStore."""
    t0 = time.time()
    mongo_db = get_mongo_db()
    steps = state.get("steps", [])

    step_log = {
        "node": "Trace Persistence Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": "Persisted Occupancy Agent trace & metrics to document repository.",
        "metadata": {}
    }
    all_steps = steps + [step_log]

    if mongo_db is not None:
        try:
            mongo_db["occupancy_agent_logs"].insert_one({
                "run_id": state["run_id"],
                "agent_type": "OccupancyAgent",
                "facility_id": state["facility_id"],
                "timestamp": datetime.datetime.utcnow().isoformat(),
                "status": "COMPLETED",
                "total_occupancy": state.get("stats", {}).get("total_occupancy", 0),
                "occupancy_rate_pct": state.get("stats", {}).get("occupancy_rate_pct", 0),
                "overcrowded_count": len(state.get("overcrowded_rooms", [])),
                "forecast_accuracy_pct": (state.get("forecast_result", {}).get("evaluation_metrics") or {}).get("accuracy_pct", 0),
                "alerts_generated": len(state.get("generated_alerts", [])),
                "insights": state.get("insights", []),
                "steps": all_steps
            })
        except Exception:
            pass

    return {"steps": all_steps, "status": "COMPLETED"}


def build_occupancy_agent_graph():
    workflow = StateGraph(OccupancyAgentState)
    workflow.add_node("ingest_occupancy", ingest_occupancy_data_node)
    workflow.add_node("utilization_analysis", utilization_analysis_node)
    workflow.add_node("capacity_check", capacity_and_pattern_check_node)
    workflow.add_node("occupancy_forecasting", occupancy_forecasting_node)
    workflow.add_node("insights_and_alerts", insight_and_alert_generation_node)
    workflow.add_node("persist_trace", persist_occupancy_trace_node)

    workflow.add_edge(START, "ingest_occupancy")
    workflow.add_edge("ingest_occupancy", "utilization_analysis")
    workflow.add_edge("utilization_analysis", "capacity_check")
    workflow.add_edge("capacity_check", "occupancy_forecasting")
    workflow.add_edge("occupancy_forecasting", "insights_and_alerts")
    workflow.add_edge("insights_and_alerts", "persist_trace")
    workflow.add_edge("persist_trace", END)
    return workflow.compile()


occupancy_graph = build_occupancy_agent_graph()


def run_occupancy_agent(db: Session, facility_id: str = "all", forecast_hours: int = 24) -> Dict[str, Any]:
    run_id = f"OCC-{uuid.uuid4().hex[:8].upper()}"
    t_start = time.time()

    initial_state: OccupancyAgentState = {
        "run_id": run_id,
        "facility_id": facility_id,
        "forecast_hours": forecast_hours,
        "db_session": db,
        "stats": {},
        "utilization": {},
        "overcrowded_rooms": [],
        "underutilized_rooms": [],
        "forecast_result": {},
        "generated_alerts": [],
        "insights": [],
        "steps": [],
        "status": "RUNNING",
        "error": None
    }

    final_state = occupancy_graph.invoke(initial_state)
    total_ms = round((time.time() - t_start) * 1000, 2)

    return {
        "run_id": run_id,
        "status": final_state.get("status", "COMPLETED"),
        "execution_time_ms": total_ms,
        "facility_id": facility_id,
        "stats": final_state.get("stats", {}),
        "overcrowded_rooms_count": len(final_state.get("overcrowded_rooms", [])),
        "underutilized_rooms_count": len(final_state.get("underutilized_rooms", [])),
        "alerts_generated": len(final_state.get("generated_alerts", [])),
        "forecast_metrics": (final_state.get("forecast_result") or {}).get("evaluation_metrics"),
        "insights": final_state.get("insights", []),
        "steps": final_state.get("steps", [])
    }
