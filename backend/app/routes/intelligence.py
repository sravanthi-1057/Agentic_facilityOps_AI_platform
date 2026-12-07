from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db, Facility, OrchestrationRun
from app.services.facility_intelligence_engine import facility_intelligence_engine
from app.services.cost_optimization_engine import cost_optimization_engine
from app.schemas.orchestration_reports import HealthWeightsRequest

router = APIRouter(prefix="/intelligence", tags=["Facility Intelligence & Health Scores (M4)"])


@router.get("/summary")
def get_intelligence_summary(
    facility_id: str = Query("all"),
    days: int = Query(30, ge=7, le=365),
    db: Session = Depends(get_db),
):
    health = facility_intelligence_engine.get_all_facility_health(db, persist=False)
    cost = cost_optimization_engine.get_summary(db, facility_id=facility_id, days=days)
    runs = db.query(OrchestrationRun).order_by(OrchestrationRun.started_at.desc()).limit(20).all()
    succ = sum(1 for r in runs if r.status in ("COMPLETED", "PARTIAL_SUCCESS"))
    exec_rate = round((succ / len(runs) * 100.0), 1) if runs else 100.0

    return {
        "facility_id": facility_id,
        "health": health,
        "cost_kpis": cost["kpis"],
        "agent_execution_success_rate_pct": exec_rate,
        "recent_orchestration_runs": len(runs),
    }


@router.get("/health-scores")
def get_health_scores(
    energy_weight: float = Query(0.30, ge=0.0, le=1.0),
    equipment_weight: float = Query(0.30, ge=0.0, le=1.0),
    occupancy_weight: float = Query(0.20, ge=0.0, le=1.0),
    security_weight: float = Query(0.20, ge=0.0, le=1.0),
    persist: bool = Query(False),
    db: Session = Depends(get_db),
):
    weights = {
        "energy": energy_weight,
        "equipment": equipment_weight,
        "occupancy": occupancy_weight,
        "security": security_weight,
    }
    return facility_intelligence_engine.get_all_facility_health(db, weights=weights, persist=persist)


@router.post("/health-scores/snapshot")
def record_health_snapshot(
    req: HealthWeightsRequest = HealthWeightsRequest(),
    db: Session = Depends(get_db),
):
    weights = req.model_dump()
    return facility_intelligence_engine.get_all_facility_health(db, weights=weights, persist=True)


@router.get("/facility/{facility_id}")
def get_facility_intelligence(facility_id: str, db: Session = Depends(get_db)):
    fac = db.query(Facility).filter(Facility.facility_id == facility_id).first()
    if not fac:
        raise HTTPException(status_code=404, detail="Facility not found")
    health = facility_intelligence_engine.compute_facility_health(db, facility_id, persist=False)
    cost = cost_optimization_engine.get_summary(db, facility_id=facility_id, days=30)
    return {
        "facility": fac.to_dict(),
        "health": health,
        "cost_summary": cost,
    }
