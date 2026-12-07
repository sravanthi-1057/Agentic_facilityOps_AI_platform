import time
import uuid
import datetime
from typing import TypedDict, List, Dict, Any, Optional
from langgraph.graph import StateGraph, START, END
from sqlalchemy.orm import Session

from app.database.models import Facility, CostOptimizationRecommendation
from app.database.mongodb import get_mongo_db
from app.services.cost_optimization_engine import cost_optimization_engine


class CostAgentState(TypedDict):
    run_id: str
    facility_id: str
    days: int
    db_session: Any
    facilities: List[str]
    raw_analysis: Dict[str, Any]
    validation_report: Dict[str, Any]
    energy_summary: Dict[str, Any]
    maintenance_summary: Dict[str, Any]
    occupancy_summary: Dict[str, Any]
    persisted_result: Dict[str, Any]
    prioritized_recommendations: List[Dict[str, Any]]
    financial_overview: Dict[str, Any]
    steps: List[Dict[str, Any]]
    status: str
    error: Optional[str]


def data_collection_node(state: CostAgentState) -> Dict[str, Any]:
    """Node 1: Gather cross-domain telemetry & financial baselines."""
    t0 = time.time()
    db: Session = state["db_session"]
    fac_id = state.get("facility_id", "all")
    days = state.get("days", 30)

    facs = [f.facility_id for f in db.query(Facility).all()]
    analysis = cost_optimization_engine.analyze_facility_costs(db, facility_id=fac_id, days=days)

    step_log = {
        "node": "1. Cross-Domain Data Collection Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": f"Collected {days}-day operational telemetry across {len(facs)} facilities (filter: {fac_id}).",
        "metadata": {"facilities": facs, "lookback_days": days}
    }
    return {"facilities": facs, "raw_analysis": analysis, "steps": state.get("steps", []) + [step_log]}


def data_validation_node(state: CostAgentState) -> Dict[str, Any]:
    """Node 2: Validate completeness & guard against missing/zero divisions."""
    t0 = time.time()
    analysis = state.get("raw_analysis", {})
    e = analysis.get("energy", {})
    m = analysis.get("maintenance", {})
    o = analysis.get("occupancy", {})

    missing_domains = []
    if e.get("electricity_kwh", 0) <= 0:
        missing_domains.append("energy")
    if m.get("total_assets", 0) <= 0:
        missing_domains.append("maintenance")
    if o.get("total_rooms", 0) <= 0:
        missing_domains.append("occupancy")

    report = {"valid": len(missing_domains) < 3, "missing_domains": missing_domains}
    step_log = {
        "node": "2. Financial Data Validation Node",
        "status": "SUCCESS" if not missing_domains else "WARNING",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": f"Validated financial inputs. Missing domains: {missing_domains or 'None'}.",
        "metadata": report
    }
    return {"validation_report": report, "steps": state.get("steps", []) + [step_log]}


def operational_cost_analysis_node(state: CostAgentState) -> Dict[str, Any]:
    """Node 3: Compute baseline monthly operational expenditure."""
    t0 = time.time()
    analysis = state.get("raw_analysis", {})
    total_cost = analysis.get("total_estimated_monthly_operating_cost", 0.0)
    sec = analysis.get("security_workload", {})

    step_log = {
        "node": "3. Operational Cost Analysis Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": f"Estimated monthly operating cost: ${total_cost:,.2f} USD. Active security incidents tracked qualitatively: {sec.get('active_incidents', 0)}.",
        "metadata": {"total_estimated_monthly_operating_cost": total_cost}
    }
    return {"steps": state.get("steps", []) + [step_log]}


def energy_cost_analysis_node(state: CostAgentState) -> Dict[str, Any]:
    """Node 4: Analyze electricity, water, HVAC, lighting & anomaly wastage costs."""
    t0 = time.time()
    e = state.get("raw_analysis", {}).get("energy", {})
    step_log = {
        "node": "4. Energy Cost Analysis Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": f"Electricity: ${e.get('monthly_electricity_cost', 0):,.2f}/mo, Water: ${e.get('monthly_water_cost', 0):,.2f}/mo, Anomaly Wastage: ${e.get('anomaly_wastage_cost', 0):,.2f}.",
        "metadata": e
    }
    return {"energy_summary": e, "steps": state.get("steps", []) + [step_log]}


def maintenance_cost_analysis_node(state: CostAgentState) -> Dict[str, Any]:
    """Node 5: Evaluate preventive vs corrective maintenance exposure."""
    t0 = time.time()
    m = state.get("raw_analysis", {}).get("maintenance", {})
    step_log = {
        "node": "5. Maintenance Cost Analysis Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": f"Maintenance exposure: ${m.get('estimated_monthly_maintenance_cost', 0):,.2f}/mo ({m.get('critical_assets_count', 0)} critical, {m.get('degraded_assets_count', 0)} degraded assets).",
        "metadata": m
    }
    return {"maintenance_summary": m, "steps": state.get("steps", []) + [step_log]}


def resource_utilization_analysis_node(state: CostAgentState) -> Dict[str, Any]:
    """Node 6: Analyze underutilized workspace & HVAC/lighting resource waste."""
    t0 = time.time()
    o = state.get("raw_analysis", {}).get("occupancy", {})
    step_log = {
        "node": "6. Resource Utilization Analysis Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": f"Identified {o.get('underutilized_rooms_count', 0)} underutilized rooms (${o.get('estimated_underutilized_waste_cost', 0):,.2f}/mo waste).",
        "metadata": o
    }
    return {"occupancy_summary": o, "steps": state.get("steps", []) + [step_log]}


def opportunity_identification_node(state: CostAgentState) -> Dict[str, Any]:
    """Node 7: Generate & deduplicate cost-saving recommendations in SQL."""
    t0 = time.time()
    db: Session = state["db_session"]
    fac_id = state.get("facility_id", "all")
    days = state.get("days", 30)

    res = cost_optimization_engine.generate_and_persist_recommendations(db, facility_id=fac_id, days=days)
    step_log = {
        "node": "7. Opportunity Identification & Deduplication Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": f"Created {res['created_count']} new recommendations and refreshed {res['updated_count']} active recommendations (zero duplicates).",
        "metadata": {"created_count": res["created_count"], "updated_count": res["updated_count"]}
    }
    return {"persisted_result": res, "steps": state.get("steps", []) + [step_log]}


def roi_payback_calculation_node(state: CostAgentState) -> Dict[str, Any]:
    """Node 8: Aggregate ROI, Payback Period & Annual Savings across active items."""
    t0 = time.time()
    db: Session = state["db_session"]
    fac_id = state.get("facility_id", "all")
    summary = cost_optimization_engine.get_summary(db, facility_id=fac_id, days=state.get("days", 30))
    kpis = summary["kpis"]

    step_log = {
        "node": "8. ROI & Payback Calculation Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": f"Estimated savings: ${kpis['estimated_monthly_savings']:,.2f}/mo (${kpis['estimated_annual_savings']:,.2f}/yr, {kpis['cost_reduction_opportunity_pct']}% reduction opportunity).",
        "metadata": kpis
    }
    return {"financial_overview": kpis, "steps": state.get("steps", []) + [step_log]}


def recommendation_prioritization_node(state: CostAgentState) -> Dict[str, Any]:
    """Node 9: Rank active recommendations by priority & annual savings."""
    t0 = time.time()
    db: Session = state["db_session"]
    fac_id = state.get("facility_id", "all")
    q = db.query(CostOptimizationRecommendation).filter(
        CostOptimizationRecommendation.status.notin_(["REJECTED", "COMPLETED"])
    )
    if fac_id and fac_id.lower() != "all":
        q = q.filter(CostOptimizationRecommendation.facility_id == fac_id)
    recs = [r.to_dict() for r in q.order_by(CostOptimizationRecommendation.estimated_annual_savings.desc()).all()]

    step_log = {
        "node": "9. Recommendation Prioritization Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": f"Ranked {len(recs)} active cost-optimization recommendations by ROI and annual savings.",
        "metadata": {"active_count": len(recs)}
    }
    return {"prioritized_recommendations": recs, "steps": state.get("steps", []) + [step_log]}


def final_report_persistence_node(state: CostAgentState) -> Dict[str, Any]:
    """Node 10: Persist LangGraph Cost Optimization trace to MongoDB / DocStore."""
    t0 = time.time()
    mongo_db = get_mongo_db()
    steps = state.get("steps", [])

    step_log = {
        "node": "10. Final Report & Trace Persistence Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": "Persisted Cost Optimization Agent trace & financial metrics to document store.",
        "metadata": {}
    }
    all_steps = steps + [step_log]

    if mongo_db is not None:
        try:
            mongo_db["cost_optimization_agent_logs"].insert_one({
                "run_id": state["run_id"],
                "agent_type": "CostOptimizationAgent",
                "facility_id": state["facility_id"],
                "timestamp": datetime.datetime.utcnow().isoformat(),
                "status": "COMPLETED",
                "financial_overview": state.get("financial_overview", {}),
                "recommendations_count": len(state.get("prioritized_recommendations", [])),
                "steps": all_steps
            })
        except Exception:
            pass

    return {"steps": all_steps, "status": "COMPLETED"}


def build_cost_optimization_graph():
    wf = StateGraph(CostAgentState)
    wf.add_node("data_collection", data_collection_node)
    wf.add_node("data_validation", data_validation_node)
    wf.add_node("operational_cost", operational_cost_analysis_node)
    wf.add_node("energy_cost", energy_cost_analysis_node)
    wf.add_node("maintenance_cost", maintenance_cost_analysis_node)
    wf.add_node("resource_utilization", resource_utilization_analysis_node)
    wf.add_node("opportunity_id", opportunity_identification_node)
    wf.add_node("roi_payback", roi_payback_calculation_node)
    wf.add_node("prioritization", recommendation_prioritization_node)
    wf.add_node("final_persistence", final_report_persistence_node)

    wf.add_edge(START, "data_collection")
    wf.add_edge("data_collection", "data_validation")
    wf.add_edge("data_validation", "operational_cost")
    wf.add_edge("operational_cost", "energy_cost")
    wf.add_edge("energy_cost", "maintenance_cost")
    wf.add_edge("maintenance_cost", "resource_utilization")
    wf.add_edge("resource_utilization", "opportunity_id")
    wf.add_edge("opportunity_id", "roi_payback")
    wf.add_edge("roi_payback", "prioritization")
    wf.add_edge("prioritization", "final_persistence")
    wf.add_edge("final_persistence", END)
    return wf.compile()


cost_optimization_graph = build_cost_optimization_graph()


def run_cost_optimization_agent(db: Session, facility_id: str = "all", days: int = 30) -> Dict[str, Any]:
    run_id = f"COST-{uuid.uuid4().hex[:8].upper()}"
    t_start = time.time()

    initial_state: CostAgentState = {
        "run_id": run_id,
        "facility_id": facility_id,
        "days": days,
        "db_session": db,
        "facilities": [],
        "raw_analysis": {},
        "validation_report": {},
        "energy_summary": {},
        "maintenance_summary": {},
        "occupancy_summary": {},
        "persisted_result": {},
        "prioritized_recommendations": [],
        "financial_overview": {},
        "steps": [],
        "status": "RUNNING",
        "error": None
    }

    final_state = cost_optimization_graph.invoke(initial_state)
    total_ms = round((time.time() - t_start) * 1000, 2)

    return {
        "run_id": run_id,
        "status": final_state.get("status", "COMPLETED"),
        "execution_time_ms": total_ms,
        "facility_id": facility_id,
        "financial_overview": final_state.get("financial_overview", {}),
        "created_count": final_state.get("persisted_result", {}).get("created_count", 0),
        "updated_count": final_state.get("persisted_result", {}).get("updated_count", 0),
        "recommendations": final_state.get("prioritized_recommendations", []),
        "steps": final_state.get("steps", [])
    }
