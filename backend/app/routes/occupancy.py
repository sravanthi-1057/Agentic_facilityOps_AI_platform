import datetime
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db, Room, OccupancyAlert
from app.database.mongodb import get_mongo_db
from app.services.occupancy_engine import occupancy_engine
from app.services.occupancy_security_simulator import occupancy_security_simulator
from app.agents.occupancy_agent import run_occupancy_agent
from app.schemas.occupancy_security import OccupancyAgentRequest

router = APIRouter(prefix="/occupancy", tags=["Occupancy Intelligence (M3)"])


def _ensure_seeded(db: Session):
    if db.query(Room).count() == 0:
        occupancy_security_simulator.seed_initial_data(db)


@router.get("/current")
@router.get("/stats")
def get_occupancy_stats(
    facility_id: str = Query("all"),
    db: Session = Depends(get_db)
):
    _ensure_seeded(db)
    return occupancy_engine.get_current_stats(db, facility_id)


@router.get("/rooms")
def get_room_occupancy(
    facility_id: str = Query("all"),
    floor: str = Query("all"),
    zone: str = Query("all"),
    db: Session = Depends(get_db)
):
    _ensure_seeded(db)
    query = db.query(Room)
    if facility_id and facility_id.lower() != "all":
        query = query.filter(Room.facility_id == facility_id)
    if floor and floor.lower() != "all":
        query = query.filter(Room.floor == floor)
    if zone and zone.lower() != "all":
        query = query.filter(Room.zone == zone)
    return [r.to_dict() for r in query.order_by(Room.facility_id, Room.floor, Room.room_id).all()]


@router.get("/trends")
def get_occupancy_trends(
    facility_id: str = Query("all"),
    hours: int = Query(72, ge=12, le=720),
    db: Session = Depends(get_db)
):
    _ensure_seeded(db)
    return occupancy_engine.get_historical_trends(db, facility_id, hours=hours)


@router.get("/utilization")
def get_space_utilization(
    facility_id: str = Query("all"),
    db: Session = Depends(get_db)
):
    _ensure_seeded(db)
    return occupancy_engine.get_space_utilization(db, facility_id)


@router.get("/heatmap")
def get_occupancy_heatmap(
    facility_id: str = Query("all"),
    db: Session = Depends(get_db)
):
    _ensure_seeded(db)
    return occupancy_engine.get_heatmap_data(db, facility_id)


@router.get("/forecasts")
def get_occupancy_forecasts(
    facility_id: str = Query("all"),
    horizon_hours: int = Query(24, ge=6, le=72),
    db: Session = Depends(get_db)
):
    _ensure_seeded(db)
    return occupancy_engine.forecast_occupancy(db, facility_id, horizon_hours=horizon_hours)


@router.get("/alerts")
def get_occupancy_alerts(
    facility_id: str = Query("all"),
    severity: str = Query("all"),
    status: str = Query("all"),
    db: Session = Depends(get_db)
):
    _ensure_seeded(db)
    query = db.query(OccupancyAlert)
    if facility_id and facility_id.lower() != "all":
        query = query.filter(OccupancyAlert.facility_id == facility_id)
    if severity and severity.lower() != "all":
        query = query.filter(OccupancyAlert.severity.ilike(severity))
    if status and status.lower() != "all":
        query = query.filter(OccupancyAlert.status.ilike(status))
    return [a.to_dict() for a in query.order_by(OccupancyAlert.created_at.desc()).all()]


@router.post("/alerts/{alert_id}/acknowledge")
def acknowledge_occupancy_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(OccupancyAlert).filter(OccupancyAlert.alert_id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Occupancy alert not found")
    alert.status = "ACKNOWLEDGED"
    db.commit()
    db.refresh(alert)
    return alert.to_dict()


@router.post("/alerts/{alert_id}/resolve")
def resolve_occupancy_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(OccupancyAlert).filter(OccupancyAlert.alert_id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Occupancy alert not found")
    alert.status = "RESOLVED"
    alert.resolved_at = datetime.datetime.utcnow()
    db.commit()
    db.refresh(alert)
    return alert.to_dict()


@router.post("/simulate")
def simulate_occupancy_tick(db: Session = Depends(get_db)):
    _ensure_seeded(db)
    return occupancy_security_simulator.simulate_live_tick(db)


@router.post("/analyze")
def trigger_occupancy_agent(
    req: OccupancyAgentRequest = OccupancyAgentRequest(),
    db: Session = Depends(get_db)
):
    _ensure_seeded(db)
    return run_occupancy_agent(db, facility_id=req.facility_id, forecast_hours=req.forecast_hours)


@router.get("/agent-logs")
def get_occupancy_agent_logs(limit: int = Query(15, ge=1, le=100)):
    mongo_db = get_mongo_db()
    if mongo_db is None:
        return []
    docs = list(mongo_db["occupancy_agent_logs"].find({}, {"_id": 0}).sort("timestamp", -1).limit(limit))
    return docs
