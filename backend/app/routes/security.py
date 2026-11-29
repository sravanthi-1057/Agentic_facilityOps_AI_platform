import datetime
from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db, AuthorizedUser, AccessLog, SecurityEvent
from app.database.mongodb import get_mongo_db
from app.services.occupancy_security_simulator import occupancy_security_simulator
from app.agents.security_agent import (
    validate_access_permissions,
    process_access_event,
    run_security_agent
)
from app.schemas.occupancy_security import (
    AccessEventRequest,
    ValidateAccessRequest,
    AlertStatusUpdateRequest,
    SecurityAgentRequest
)

router = APIRouter(prefix="/security", tags=["Security & Access Intelligence (M3)"])


def _ensure_seeded(db: Session):
    if db.query(AuthorizedUser).count() == 0:
        occupancy_security_simulator.seed_initial_data(db)


@router.get("/summary")
def get_security_summary(
    facility_id: str = Query("all"),
    db: Session = Depends(get_db)
):
    _ensure_seeded(db)
    ev_q = db.query(SecurityEvent)
    log_q = db.query(AccessLog)

    if facility_id and facility_id.lower() != "all":
        ev_q = ev_q.filter(SecurityEvent.facility_id == facility_id)
        log_q = log_q.filter(AccessLog.facility_id == facility_id)

    events = ev_q.all()
    logs = log_q.all()

    allowed_count = sum(1 for l in logs if l.access_status == "ALLOWED")
    denied_count = sum(1 for l in logs if l.access_status == "DENIED")
    high_critical = sum(1 for e in events if e.severity in ("High", "Critical") and e.status != "RESOLVED")
    active_events = sum(1 for e in events if e.status != "RESOLVED")

    # Security events by location
    loc_map: Dict[str, int] = {}
    for e in events:
        loc_map[e.location] = loc_map.get(e.location, 0) + 1
    events_by_location = [
        {"location": k, "count": v}
        for k, v in sorted(loc_map.items(), key=lambda x: x[1], reverse=True)
    ]

    # Severity breakdown
    sev_map = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
    for e in events:
        if e.severity in sev_map:
            sev_map[e.severity] += 1

    return {
        "facility_id": facility_id,
        "total_security_events": len(events),
        "active_security_events": active_events,
        "unauthorized_attempts": denied_count,
        "high_severity_alerts": high_critical,
        "authorized_access_count": allowed_count,
        "denied_access_count": denied_count,
        "total_access_logs": len(logs),
        "authorization_rate_pct": round((allowed_count / len(logs) * 100.0), 1) if logs else 100.0,
        "events_by_location": events_by_location,
        "severity_breakdown": sev_map,
        "is_simulated": True
    }


@router.get("/events")
@router.get("/alerts")
def get_security_events(
    facility_id: str = Query("all"),
    severity: str = Query("all"),
    status: str = Query("all"),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db)
):
    _ensure_seeded(db)
    query = db.query(SecurityEvent)
    if facility_id and facility_id.lower() != "all":
        query = query.filter(SecurityEvent.facility_id == facility_id)
    if severity and severity.lower() != "all":
        query = query.filter(SecurityEvent.severity.ilike(severity))
    if status and status.lower() != "all":
        query = query.filter(SecurityEvent.status.ilike(status))
    return [e.to_dict() for e in query.order_by(SecurityEvent.timestamp.desc()).limit(limit).all()]


@router.patch("/events/{event_id}")
def update_security_event(
    event_id: int,
    req: AlertStatusUpdateRequest,
    db: Session = Depends(get_db)
):
    evt = db.query(SecurityEvent).filter(SecurityEvent.event_id == event_id).first()
    if not evt:
        raise HTTPException(status_code=404, detail="Security event not found")
    new_status = req.status.upper()
    if new_status not in ("NEW", "ACKNOWLEDGED", "INVESTIGATING", "RESOLVED"):
        raise HTTPException(status_code=400, detail="Invalid status")
    evt.status = new_status
    if req.investigation_notes is not None:
        evt.investigation_notes = req.investigation_notes
    if new_status == "RESOLVED":
        evt.resolved_at = datetime.datetime.utcnow()
    db.commit()
    db.refresh(evt)
    return evt.to_dict()


@router.post("/alerts/{event_id}/acknowledge")
def acknowledge_security_alert(event_id: int, db: Session = Depends(get_db)):
    evt = db.query(SecurityEvent).filter(SecurityEvent.event_id == event_id).first()
    if not evt:
        raise HTTPException(status_code=404, detail="Security alert not found")
    evt.status = "ACKNOWLEDGED"
    db.commit()
    db.refresh(evt)
    return evt.to_dict()


@router.post("/alerts/{event_id}/resolve")
def resolve_security_alert(event_id: int, db: Session = Depends(get_db)):
    evt = db.query(SecurityEvent).filter(SecurityEvent.event_id == event_id).first()
    if not evt:
        raise HTTPException(status_code=404, detail="Security alert not found")
    evt.status = "RESOLVED"
    evt.resolved_at = datetime.datetime.utcnow()
    db.commit()
    db.refresh(evt)
    return evt.to_dict()


@router.post("/access-events")
def ingest_access_event(req: AccessEventRequest, db: Session = Depends(get_db)):
    """Executes the 10-step Access Monitoring Workflow for a physical/simulated RFID access event."""
    _ensure_seeded(db)
    ts = None
    if req.timestamp:
        try:
            ts = datetime.datetime.fromisoformat(req.timestamp.replace("Z", "+00:00")).replace(tzinfo=None)
        except Exception:
            ts = datetime.datetime.utcnow()

    return process_access_event(
        db=db,
        user_id=req.user_id,
        facility_id=req.facility_id,
        location=req.location,
        zone=req.zone,
        access_type=req.access_type,
        timestamp=ts,
        is_simulated=req.is_simulated
    )


@router.post("/validate-access")
def validate_access(req: ValidateAccessRequest, db: Session = Depends(get_db)):
    _ensure_seeded(db)
    allowed, user_dict, reason, is_restricted = validate_access_permissions(
        db, req.user_id, req.facility_id, req.zone
    )
    return {
        "user_id": req.user_id,
        "facility_id": req.facility_id,
        "zone": req.zone,
        "access_status": "ALLOWED" if allowed else "DENIED",
        "is_restricted_zone": is_restricted,
        "reason": reason,
        "user": user_dict
    }


@router.get("/access-logs")
def get_access_history(
    facility_id: str = Query("all"),
    access_status: str = Query("all"),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db)
):
    _ensure_seeded(db)
    query = db.query(AccessLog)
    if facility_id and facility_id.lower() != "all":
        query = query.filter(AccessLog.facility_id == facility_id)
    if access_status and access_status.lower() != "all":
        query = query.filter(AccessLog.access_status.ilike(access_status))
    return [l.to_dict() for l in query.order_by(AccessLog.timestamp.desc()).limit(limit).all()]


@router.get("/unauthorized")
def get_unauthorized_attempts(
    facility_id: str = Query("all"),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db)
):
    _ensure_seeded(db)
    query = db.query(AccessLog).filter(AccessLog.access_status == "DENIED")
    if facility_id and facility_id.lower() != "all":
        query = query.filter(AccessLog.facility_id == facility_id)
    return [l.to_dict() for l in query.order_by(AccessLog.timestamp.desc()).limit(limit).all()]


@router.get("/users")
def get_authorized_users(db: Session = Depends(get_db)):
    _ensure_seeded(db)
    return [u.to_dict() for u in db.query(AuthorizedUser).order_by(AuthorizedUser.user_id).all()]


@router.post("/analyze")
def trigger_security_agent(
    req: SecurityAgentRequest = SecurityAgentRequest(),
    db: Session = Depends(get_db)
):
    _ensure_seeded(db)
    return run_security_agent(db, facility_id=req.facility_id, lookback_hours=req.lookback_hours)


@router.get("/agent-logs")
def get_security_agent_logs(limit: int = Query(15, ge=1, le=100)):
    mongo_db = get_mongo_db()
    if mongo_db is None:
        return []
    docs = list(mongo_db["security_agent_logs"].find({}, {"_id": 0}).sort("timestamp", -1).limit(limit))
    return docs
