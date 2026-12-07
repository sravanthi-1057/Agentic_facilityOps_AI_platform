import datetime
from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import (
    get_db,
    CostOptimizationRecommendation,
    RecommendationAction,
)
from app.database.mongodb import get_mongo_db
from app.services.cost_optimization_engine import cost_optimization_engine
from app.agents.cost_optimization_agent import run_cost_optimization_agent
from app.schemas.cost_optimization import (
    CostOptimizationRunRequest,
    RecommendationUpdateRequest,
)

router = APIRouter(prefix="/cost-optimization", tags=["Cost Optimization (M4)"])


def _ensure_cost_seeded(db: Session):
    cost_optimization_engine.ensure_cost_records_seeded(db)
    if db.query(CostOptimizationRecommendation).count() == 0:
        cost_optimization_engine.generate_and_persist_recommendations(db, facility_id="all", days=30)


@router.get("/summary")
def get_cost_summary(
    facility_id: str = Query("all"),
    days: int = Query(30, ge=7, le=365),
    category: str = Query("all"),
    status: str = Query("all"),
    db: Session = Depends(get_db),
):
    _ensure_cost_seeded(db)
    return cost_optimization_engine.get_summary(
        db, facility_id=facility_id, days=days, category=category, status=status
    )


@router.get("/analysis")
def get_cost_analysis(
    facility_id: str = Query("all"),
    days: int = Query(30, ge=7, le=365),
    db: Session = Depends(get_db),
):
    _ensure_cost_seeded(db)
    return cost_optimization_engine.analyze_facility_costs(db, facility_id=facility_id, days=days)


@router.post("/run")
def run_cost_agent(
    req: CostOptimizationRunRequest = CostOptimizationRunRequest(),
    db: Session = Depends(get_db),
):
    _ensure_cost_seeded(db)
    return run_cost_optimization_agent(db, facility_id=req.facility_id, days=req.days)


@router.get("/recommendations")
def list_recommendations(
    facility_id: str = Query("all"),
    category: str = Query("all"),
    status: str = Query("all"),
    priority: str = Query("all"),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    _ensure_cost_seeded(db)
    q = db.query(CostOptimizationRecommendation)
    if facility_id and facility_id.lower() != "all":
        q = q.filter(CostOptimizationRecommendation.facility_id == facility_id)
    if category and category.lower() != "all":
        q = q.filter(CostOptimizationRecommendation.category.ilike(category))
    if status and status.lower() != "all":
        q = q.filter(CostOptimizationRecommendation.status.ilike(status))
    if priority and priority.lower() != "all":
        q = q.filter(CostOptimizationRecommendation.priority.ilike(priority))
    rows = q.order_by(CostOptimizationRecommendation.estimated_annual_savings.desc()).limit(limit).all()
    return [r.to_dict() for r in rows]


@router.get("/recommendations/{rec_id}")
def get_recommendation_detail(rec_id: int, db: Session = Depends(get_db)):
    rec = db.query(CostOptimizationRecommendation).filter(
        CostOptimizationRecommendation.recommendation_id == rec_id
    ).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    data = rec.to_dict()
    data["history"] = [a.to_dict() for a in rec.actions]
    return data


@router.patch("/recommendations/{rec_id}")
def update_recommendation(
    rec_id: int,
    req: RecommendationUpdateRequest,
    db: Session = Depends(get_db),
):
    rec = db.query(CostOptimizationRecommendation).filter(
        CostOptimizationRecommendation.recommendation_id == rec_id
    ).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")

    prev_status = rec.status
    action_types = []

    if req.status:
        new_status = req.status.upper()
        if new_status not in ("NEW", "APPROVED", "IN_PROGRESS", "COMPLETED", "REJECTED"):
            raise HTTPException(status_code=400, detail="Invalid recommendation status")
        rec.status = new_status
        if new_status == "APPROVED" and not rec.approved_at:
            rec.approved_at = datetime.datetime.utcnow()
        if new_status == "COMPLETED":
            rec.completed_at = datetime.datetime.utcnow()
        action_types.append(new_status)

    if req.priority:
        if req.priority not in ("Low", "Medium", "High", "Critical"):
            raise HTTPException(status_code=400, detail="Invalid priority")
        rec.priority = req.priority
        action_types.append("PRIORITY_CHANGED")

    if req.responsible_person is not None:
        rec.responsible_person = req.responsible_person

    if req.actual_monthly_savings is not None:
        rec.actual_monthly_savings = float(req.actual_monthly_savings)
        action_types.append("ACTUAL_SAVINGS_RECORDED")

    rec.updated_at = datetime.datetime.utcnow()

    db.add(RecommendationAction(
        recommendation_id=rec.recommendation_id,
        action_type=",".join(action_types) if action_types else "UPDATED",
        previous_status=prev_status,
        new_status=rec.status,
        actor=req.actor or "Facility Manager",
        notes=req.notes,
    ))
    db.commit()
    db.refresh(rec)
    data = rec.to_dict()
    data["history"] = [a.to_dict() for a in rec.actions]
    return data


@router.get("/history")
def get_cost_optimization_history(limit: int = Query(20, ge=1, le=100)):
    mongo_db = get_mongo_db()
    if mongo_db is None:
        return []
    docs = list(mongo_db["cost_optimization_agent_logs"].find({}, {"_id": 0}).sort("timestamp", -1).limit(limit))
    return docs
