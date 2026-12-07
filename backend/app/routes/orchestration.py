from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db, OrchestrationRun, OrchestrationAgentResult
from app.agents.facility_orchestrator import run_facility_orchestration
from app.schemas.orchestration_reports import OrchestrationRunRequest

router = APIRouter(prefix="/orchestration", tags=["Cross-Agent Orchestration (M4)"])


@router.post("/run")
def trigger_orchestration(
    req: OrchestrationRunRequest = OrchestrationRunRequest(),
    db: Session = Depends(get_db),
):
    try:
        return run_facility_orchestration(
            db=db,
            facility_id=req.facility_id,
            selected_agents=req.selected_agents,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.get("/status/{run_id}")
def get_orchestration_status(run_id: str, db: Session = Depends(get_db)):
    row = db.query(OrchestrationRun).filter(OrchestrationRun.run_id == run_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Orchestration run not found")
    return row.to_dict()


@router.get("/history")
def get_orchestration_history(
    facility_id: str = Query("all"),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = db.query(OrchestrationRun)
    if facility_id and facility_id.lower() != "all":
        q = q.filter(OrchestrationRun.facility_id == facility_id)
    rows = q.order_by(OrchestrationRun.started_at.desc()).limit(limit).all()

    total_runs = len(rows)
    succ_runs = sum(1 for r in rows if r.status in ("COMPLETED", "PARTIAL_SUCCESS"))
    success_rate = round((succ_runs / total_runs * 100.0), 1) if total_runs > 0 else 100.0

    return {
        "total_runs": total_runs,
        "agent_execution_success_rate_pct": success_rate,
        "runs": [r.to_dict() for r in rows],
    }


@router.get("/{run_id}/results")
def get_orchestration_agent_results(run_id: str, db: Session = Depends(get_db)):
    row = db.query(OrchestrationRun).filter(OrchestrationRun.run_id == run_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Orchestration run not found")
    results = db.query(OrchestrationAgentResult).filter(
        OrchestrationAgentResult.run_id == run_id
    ).all()
    return [r.to_dict() for r in results]
