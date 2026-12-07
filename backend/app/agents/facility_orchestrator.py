import time
import uuid
import json
import datetime
import threading
from typing import TypedDict, List, Dict, Any, Optional
from langgraph.graph import StateGraph, START, END
from sqlalchemy.orm import Session

from app.database.models import (
    Facility,
    OrchestrationRun,
    OrchestrationAgentResult,
)
from app.database.mongodb import get_mongo_db
from app.agents.energy_agent import execute_energy_agent
from app.agents.maintenance_agent import execute_maintenance_agent
from app.agents.occupancy_agent import run_occupancy_agent
from app.agents.security_agent import run_security_agent
from app.agents.cost_optimization_agent import run_cost_optimization_agent
from app.services.facility_intelligence_engine import facility_intelligence_engine

ALL_AGENTS = ["energy", "maintenance", "occupancy", "security", "cost_optimization"]
_orchestration_lock = threading.Lock()


class OrchestratorState(TypedDict):
    run_id: str
    facility_id: str
    selected_agents: List[str]
    db_session: Any
    facilities: List[Dict[str, Any]]
    agent_outputs: Dict[str, Dict[str, Any]]
    agent_records: List[Dict[str, Any]]
    cross_domain_patterns: List[Dict[str, Any]]
    health_scores: Dict[str, Any]
    consolidated_summary: str
    final_status: str
    steps: List[Dict[str, Any]]


def collect_facility_context_node(state: OrchestratorState) -> Dict[str, Any]:
    """Node 1: Gather registered facilities and initialize orchestration context."""
    t0 = time.time()
    db: Session = state["db_session"]
    fac_id = state.get("facility_id", "all")

    q = db.query(Facility)
    if fac_id and fac_id.lower() != "all":
        q = q.filter(Facility.facility_id == fac_id)
    facs = [f.to_dict() for f in q.all()]

    step_log = {
        "node": "1. Facility Context Collection Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": f"Prepared orchestration context for {len(facs)} facility(ies): {[f['facility_id'] for f in facs]}.",
    }
    return {"facilities": facs, "steps": state.get("steps", []) + [step_log]}


def _run_single_agent(agent_name: str, db: Session, facility_id: str) -> Dict[str, Any]:
    """Executes an individual domain agent with isolated error handling."""
    t0 = time.time()
    try:
        if agent_name == "energy":
            res = execute_energy_agent(db, facility_id=facility_id, lookback_days=14)
            summary = f"Analyzed energy telemetry; {res.get('anomalies_detected', 0)} anomalies, {res.get('recommendations_generated', 0)} recs."
            metrics = {"anomalies_detected": res.get("anomalies_detected", 0), "recommendations": res.get("recommendations_generated", 0)}
        elif agent_name == "maintenance":
            res = execute_maintenance_agent(db, facility_id=facility_id)
            summary = f"Evaluated {res.get('assets_analyzed', 0)} assets; {res.get('alerts_generated', 0)} alerts."
            metrics = {"assets_analyzed": res.get("assets_analyzed", 0), "alerts_generated": res.get("alerts_generated", 0)}
        elif agent_name == "occupancy":
            res = run_occupancy_agent(db, facility_id=facility_id, forecast_hours=24)
            acc = (res.get("forecast_metrics") or {}).get("accuracy_pct", 0)
            summary = f"Analyzed space utilization ({res.get('overcrowded_rooms_count', 0)} overcrowded); forecast accuracy {acc}%."
            metrics = {"overcrowded_rooms": res.get("overcrowded_rooms_count", 0), "forecast_accuracy_pct": acc}
        elif agent_name == "security":
            res = run_security_agent(db, facility_id=facility_id, lookback_hours=24)
            summary = f"Audited {res.get('access_logs_reviewed', 0)} access logs; {res.get('denied_attempts_found', 0)} denied attempts."
            metrics = {"access_logs_reviewed": res.get("access_logs_reviewed", 0), "denied_attempts": res.get("denied_attempts_found", 0)}
        else:
            raise ValueError(f"Unknown agent: {agent_name}")

        return {
            "agent_name": agent_name,
            "status": "SUCCESS",
            "duration_ms": round((time.time() - t0) * 1000, 2),
            "summary": summary,
            "metrics": metrics,
            "raw_result": res,
            "error_message": None,
        }
    except Exception as exc:
        return {
            "agent_name": agent_name,
            "status": "FAILED",
            "duration_ms": round((time.time() - t0) * 1000, 2),
            "summary": f"{agent_name} agent failed: {str(exc)[:180]}",
            "metrics": {},
            "raw_result": None,
            "error_message": str(exc)[:450],
        }


def invoke_domain_agents_node(state: OrchestratorState) -> Dict[str, Any]:
    """Node 2: Invoke selected M1-M3 domain agents with isolated partial-failure handling."""
    t0 = time.time()
    db: Session = state["db_session"]
    fac_id = state.get("facility_id", "all")
    selected = state.get("selected_agents", ALL_AGENTS)

    domain_agents = [a for a in selected if a in ("energy", "maintenance", "occupancy", "security")]
    outputs = {}
    records = []

    for ag in domain_agents:
        rec = _run_single_agent(ag, db, fac_id)
        outputs[ag] = rec
        records.append(rec)

    succ = sum(1 for r in records if r["status"] == "SUCCESS")
    fail = sum(1 for r in records if r["status"] == "FAILED")

    step_log = {
        "node": "2. Domain Agent Execution Node",
        "status": "SUCCESS" if fail == 0 else ("PARTIAL" if succ > 0 else "FAILED"),
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": f"Executed {len(domain_agents)} domain agents ({succ} succeeded, {fail} failed).",
    }
    return {
        "agent_outputs": outputs,
        "agent_records": records,
        "steps": state.get("steps", []) + [step_log],
    }


def cross_domain_pattern_node(state: OrchestratorState) -> Dict[str, Any]:
    """Node 3: Identify cross-domain operational correlations across agent outputs."""
    t0 = time.time()
    outputs = state.get("agent_outputs", {})
    patterns: List[Dict[str, Any]] = []

    e_metrics = (outputs.get("energy") or {}).get("metrics", {})
    m_metrics = (outputs.get("maintenance") or {}).get("metrics", {})
    o_metrics = (outputs.get("occupancy") or {}).get("metrics", {})
    s_metrics = (outputs.get("security") or {}).get("metrics", {})

    if e_metrics.get("anomalies_detected", 0) > 0 and m_metrics.get("alerts_generated", 0) > 0:
        patterns.append({
            "pattern": "Energy-Maintenance Drift Correlation",
            "severity": "High",
            "insight": "Energy anomalies co-occur with degraded HVAC/chiller asset alerts; mechanical wear is likely driving excess kWh draw.",
            "recommended_action": "Prioritize preventive maintenance on high-draw HVAC assets before peak load."
        })

    if o_metrics.get("overcrowded_rooms", 0) > 0 and e_metrics.get("anomalies_detected", 0) > 0:
        patterns.append({
            "pattern": "Occupancy-HVAC Thermal Load Spike",
            "severity": "Medium",
            "insight": f"{o_metrics.get('overcrowded_rooms')} overcrowded rooms coincide with elevated energy anomalies.",
            "recommended_action": "Reallocate overflow room bookings and balance zone cooling schedules."
        })

    if s_metrics.get("denied_attempts", 0) > 0:
        patterns.append({
            "pattern": "Physical Security & Access Pressure",
            "severity": "Medium",
            "insight": f"{s_metrics.get('denied_attempts')} denied RFID access events detected; review restricted zone access logs.",
            "recommended_action": "Audit badge permissions and verify after-hours zone schedules."
        })

    if not patterns:
        patterns.append({
            "pattern": "Cross-Domain Nominal Alignment",
            "severity": "Low",
            "insight": "All active domain agents report balanced operational telemetry without severe cross-domain compounding.",
            "recommended_action": "Continue routine automated monitoring."
        })

    step_log = {
        "node": "3. Cross-Domain Pattern Synthesis Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": f"Identified {len(patterns)} cross-domain operational pattern(s).",
    }
    return {"cross_domain_patterns": patterns, "steps": state.get("steps", []) + [step_log]}


def invoke_cost_optimization_node(state: OrchestratorState) -> Dict[str, Any]:
    """Node 4: Pass cross-domain insights to Cost Optimization Agent."""
    t0 = time.time()
    db: Session = state["db_session"]
    fac_id = state.get("facility_id", "all")
    selected = state.get("selected_agents", ALL_AGENTS)
    records = list(state.get("agent_records", []))
    outputs = dict(state.get("agent_outputs", {}))

    if "cost_optimization" in selected:
        t_ag = time.time()
        try:
            res = run_cost_optimization_agent(db, facility_id=fac_id, days=30)
            ov = res.get("financial_overview", {})
            rec = {
                "agent_name": "cost_optimization",
                "status": "SUCCESS",
                "duration_ms": round((time.time() - t_ag) * 1000, 2),
                "summary": f"Generated {res.get('created_count', 0)} new & {res.get('updated_count', 0)} updated recs (${ov.get('estimated_annual_savings', 0):,.2f}/yr potential).",
                "metrics": ov,
                "raw_result": res,
                "error_message": None,
            }
        except Exception as exc:
            rec = {
                "agent_name": "cost_optimization",
                "status": "FAILED",
                "duration_ms": round((time.time() - t_ag) * 1000, 2),
                "summary": f"Cost Optimization Agent failed: {str(exc)[:180]}",
                "metrics": {},
                "raw_result": None,
                "error_message": str(exc)[:450],
            }
        outputs["cost_optimization"] = rec
        records.append(rec)

    step_log = {
        "node": "4. Cost Optimization Integration Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": "Synchronized cross-domain insights with Cost Optimization Agent.",
    }
    return {
        "agent_outputs": outputs,
        "agent_records": records,
        "steps": state.get("steps", []) + [step_log],
    }


def compute_health_and_persist_node(state: OrchestratorState) -> Dict[str, Any]:
    """Node 5: Compute consolidated Facility Health Scores & persist orchestration run."""
    t0 = time.time()
    db: Session = state["db_session"]
    fac_id = state.get("facility_id", "all")
    records = state.get("agent_records", [])
    patterns = state.get("cross_domain_patterns", [])

    health_res = facility_intelligence_engine.get_all_facility_health(db, persist=True)

    succ = sum(1 for r in records if r["status"] == "SUCCESS")
    fail = sum(1 for r in records if r["status"] == "FAILED")
    if fail == 0 and succ > 0:
        final_status = "COMPLETED"
    elif succ > 0 and fail > 0:
        final_status = "PARTIAL_SUCCESS"
    else:
        final_status = "FAILED"

    summary_text = (
        f"Orchestration {final_status}: {succ}/{len(records)} agents succeeded. "
        f"Portfolio Health Score: {health_res.get('overall_portfolio_score', 0)}/100. "
        f"Identified {len(patterns)} cross-domain pattern(s)."
    )

    step_log = {
        "node": "5. Health Score & Persistence Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": summary_text,
    }
    all_steps = state.get("steps", []) + [step_log]
    total_ms = round(sum(s.get("duration_ms", 0) for s in all_steps), 2)

    # Persist OrchestrationRun & OrchestrationAgentResults in SQL
    run_row = OrchestrationRun(
        run_id=state["run_id"],
        facility_id=fac_id,
        trigger_mode="ALL_AGENTS" if len(state["selected_agents"]) == len(ALL_AGENTS) else "SELECTED_AGENTS",
        selected_agents_json=json.dumps(state["selected_agents"]),
        status=final_status,
        total_duration_ms=total_ms,
        cross_domain_patterns_json=json.dumps(patterns),
        consolidated_summary=summary_text,
        started_at=datetime.datetime.utcnow(),
        completed_at=datetime.datetime.utcnow(),
    )
    db.add(run_row)
    db.flush()

    for r in records:
        db.add(OrchestrationAgentResult(
            run_id=state["run_id"],
            agent_name=r["agent_name"],
            status=r["status"],
            duration_ms=r["duration_ms"],
            summary=r["summary"],
            metrics_json=json.dumps(r["metrics"]),
            error_message=r["error_message"],
            executed_at=datetime.datetime.utcnow(),
        ))
    db.commit()

    # Persist trace in MongoDB / DocStore
    mongo_db = get_mongo_db()
    if mongo_db is not None:
        try:
            mongo_db["orchestration_logs"].insert_one({
                "run_id": state["run_id"],
                "facility_id": fac_id,
                "status": final_status,
                "total_duration_ms": total_ms,
                "cross_domain_patterns": patterns,
                "steps": all_steps,
                "timestamp": datetime.datetime.utcnow().isoformat(),
            })
        except Exception:
            pass

    return {
        "health_scores": health_res,
        "consolidated_summary": summary_text,
        "final_status": final_status,
        "steps": all_steps,
    }


def build_orchestrator_graph():
    wf = StateGraph(OrchestratorState)
    wf.add_node("collect_context", collect_facility_context_node)
    wf.add_node("invoke_domain", invoke_domain_agents_node)
    wf.add_node("cross_domain", cross_domain_pattern_node)
    wf.add_node("invoke_cost", invoke_cost_optimization_node)
    wf.add_node("health_persist", compute_health_and_persist_node)

    wf.add_edge(START, "collect_context")
    wf.add_edge("collect_context", "invoke_domain")
    wf.add_edge("invoke_domain", "cross_domain")
    wf.add_edge("cross_domain", "invoke_cost")
    wf.add_edge("invoke_cost", "health_persist")
    wf.add_edge("health_persist", END)
    return wf.compile()


orchestrator_graph = build_orchestrator_graph()


def run_facility_orchestration(
    db: Session,
    facility_id: str = "all",
    selected_agents: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Thread-safe entry point preventing duplicate concurrent orchestration runs."""
    if not _orchestration_lock.acquire(blocking=False):
        raise RuntimeError("An orchestration run is already in progress. Please wait for it to finish.")

    try:
        agents = [a for a in (selected_agents or ALL_AGENTS) if a in ALL_AGENTS]
        if not agents:
            agents = list(ALL_AGENTS)

        run_id = f"ORCH-{uuid.uuid4().hex[:8].upper()}"
        t_start = time.time()

        initial_state: OrchestratorState = {
            "run_id": run_id,
            "facility_id": facility_id,
            "selected_agents": agents,
            "db_session": db,
            "facilities": [],
            "agent_outputs": {},
            "agent_records": [],
            "cross_domain_patterns": [],
            "health_scores": {},
            "consolidated_summary": "",
            "final_status": "RUNNING",
            "steps": [],
        }

        final_state = orchestrator_graph.invoke(initial_state)
        total_ms = round((time.time() - t_start) * 1000, 2)

        return {
            "run_id": run_id,
            "facility_id": facility_id,
            "status": final_state.get("final_status", "COMPLETED"),
            "execution_time_ms": total_ms,
            "selected_agents": agents,
            "consolidated_summary": final_state.get("consolidated_summary", ""),
            "cross_domain_patterns": final_state.get("cross_domain_patterns", []),
            "health_scores": final_state.get("health_scores", {}),
            "agent_results": [
                {
                    "agent_name": r["agent_name"],
                    "status": r["status"],
                    "duration_ms": r["duration_ms"],
                    "summary": r["summary"],
                    "metrics": r["metrics"],
                    "error_message": r["error_message"],
                }
                for r in final_state.get("agent_records", [])
            ],
            "steps": final_state.get("steps", []),
        }
    finally:
        _orchestration_lock.release()
