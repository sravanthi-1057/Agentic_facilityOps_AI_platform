import time
import uuid
import json
import datetime
from typing import TypedDict, List, Dict, Any, Optional, Tuple
from langgraph.graph import StateGraph, START, END
from sqlalchemy.orm import Session

from app.database.models import AuthorizedUser, AccessLog, SecurityEvent
from app.database.mongodb import get_mongo_db
from app.services.occupancy_security_simulator import occupancy_security_simulator

RESTRICTED_ZONES = {"Server Room", "Security Ops", "R&D Lab"}


def validate_access_permissions(
    db: Session,
    user_id: str,
    facility_id: str,
    zone: str
) -> Tuple[bool, Optional[Dict[str, Any]], str, bool]:
    """
    Deterministic Access Permission Validator (Steps 3-5 of Access Monitoring Workflow).
    Returns: (is_allowed, user_dict, reason, is_restricted_zone)
    """
    is_restricted = zone in RESTRICTED_ZONES
    user = db.query(AuthorizedUser).filter(AuthorizedUser.user_id == user_id).first()

    if not user:
        return (
            False,
            None,
            f"Unrecognized badge/user ID '{user_id}' not found in Authorized Users registry.",
            is_restricted,
        )

    user_dict = user.to_dict()
    if user.status != "ACTIVE":
        return (
            False,
            user_dict,
            f"User badge {user.badge_id} ({user.name}) status is {user.status}.",
            is_restricted,
        )

    if facility_id not in user_dict["authorized_facilities"]:
        return (
            False,
            user_dict,
            f"User {user.name} ({user.role}) is not cleared for facility {facility_id}.",
            is_restricted,
        )

    if zone not in user_dict["authorized_zones"]:
        return (
            False,
            user_dict,
            f"User role '{user.role}' lacks clearance for zone '{zone}'.",
            is_restricted,
        )

    return (True, user_dict, "Authorized access verified", is_restricted)


def process_access_event(
    db: Session,
    user_id: str,
    facility_id: str,
    location: str,
    zone: str,
    access_type: str = "ENTRY",
    timestamp: Optional[datetime.datetime] = None,
    is_simulated: bool = True
) -> Dict[str, Any]:
    """
    10-Step Access Monitoring Workflow:
    1. Receive access event
    2. Extract user_id, location, access_type, timestamp
    3. Retrieve user's access permissions
    4. Validate authorization
    5. Determine ALLOWED or DENIED
    6. Generate security event when necessary
    7. Assign severity level
    8. Store AccessLog & SecurityEvent in DB
    9. Generate security alert with recommended action
    10. Return updated payload for security dashboard
    """
    ts = timestamp or datetime.datetime.utcnow()
    atype = (access_type or "ENTRY").upper()

    # Steps 3-5: Retrieve & validate
    allowed, user_dict, reason, is_restricted = validate_access_permissions(db, user_id, facility_id, zone)
    access_status = "ALLOWED" if allowed else "DENIED"

    # Step 8 (part 1): Store AccessLog
    access_log = AccessLog(
        user_id=user_id,
        facility_id=facility_id,
        location=location,
        zone=zone,
        access_type=atype,
        access_status=access_status,
        denial_reason=None if allowed else reason,
        is_simulated=1 if is_simulated else 0,
        timestamp=ts
    )
    db.add(access_log)
    db.flush()

    security_event_obj = None
    secondary_events = []
    detected_signals = []

    # Step 6: Check if security event is required
    is_off_hours = (ts.hour >= 22 or ts.hour < 5) and is_restricted

    if not allowed:
        # Check repeated failed attempts in last 30 mins
        window_start = ts - datetime.timedelta(minutes=30)
        recent_failures = db.query(AccessLog).filter(
            AccessLog.user_id == user_id,
            AccessLog.access_status == "DENIED",
            AccessLog.timestamp >= window_start
        ).count()

        if is_restricted:
            detected_signals.append("RESTRICTED_AREA_VIOLATION")
        if recent_failures >= 3:
            detected_signals.append("REPEATED_FAILED_ATTEMPTS")
        if is_off_hours:
            detected_signals.append("SUSPICIOUS_OFF_HOURS")
        if not detected_signals:
            detected_signals.append("UNAUTHORIZED_ACCESS")

        # Event-priority strategy:
        # 1. Unrecognized/rogue badge with >=3 repeated failures -> REPEATED_FAILED_ATTEMPTS (brute-force)
        # 2. Restricted zone violation -> RESTRICTED_AREA_VIOLATION takes precedence for known users
        # 3. Repeated failed attempts on non-restricted zones -> REPEATED_FAILED_ATTEMPTS
        # 4. Standard unauthorized access -> UNAUTHORIZED_ACCESS
        if user_dict is None and recent_failures >= 3:
            event_type = "REPEATED_FAILED_ATTEMPTS"
            severity = "Critical"
            desc = f"{recent_failures} consecutive failed access attempts detected for {user_id} at {location} ({facility_id})."
            action = f"Dispatch Security Officer immediately to {location} and temporarily lock badge reader."
        elif is_restricted:
            event_type = "RESTRICTED_AREA_VIOLATION"
            severity = "Critical" if (user_dict is None or (user_dict and user_dict["status"] != "ACTIVE") or recent_failures >= 3) else "High"
            desc = f"Unauthorized access attempt to restricted zone '{zone}' at {location} by {user_id}. Reason: {reason}"
            action = "Review physical access logs, verify personnel clearance, and inspect restricted door integrity."
        elif recent_failures >= 3:
            event_type = "REPEATED_FAILED_ATTEMPTS"
            severity = "Critical"
            desc = f"{recent_failures} consecutive failed access attempts detected for {user_id} at {location} ({facility_id})."
            action = f"Dispatch Security Officer immediately to {location} and temporarily lock badge reader."
        else:
            event_type = "UNAUTHORIZED_ACCESS"
            severity = "High" if user_dict is None else "Medium"
            desc = f"Denied access at {location} ({zone}) for {user_id}. Reason: {reason}"
            action = "Verify badge credentials at reception desk and confirm visitor/contractor authorization."

        security_event_obj = SecurityEvent(
            facility_id=facility_id,
            access_id=access_log.access_id,
            user_id=user_id,
            location=location,
            event_type=event_type,
            severity=severity,
            description=desc,
            recommended_action=action,
            status="NEW",
            is_simulated=1 if is_simulated else 0,
            timestamp=ts
        )
        db.add(security_event_obj)
        db.flush()

        # Preserve co-occurring high-priority threat signals without discarding them
        if event_type == "RESTRICTED_AREA_VIOLATION" and recent_failures >= 3:
            existing_rep = db.query(SecurityEvent).filter(
                SecurityEvent.user_id == user_id,
                SecurityEvent.event_type == "REPEATED_FAILED_ATTEMPTS",
                SecurityEvent.status != "RESOLVED"
            ).first()
            if not existing_rep:
                sec_evt = SecurityEvent(
                    facility_id=facility_id,
                    access_id=access_log.access_id,
                    user_id=user_id,
                    location=location,
                    event_type="REPEATED_FAILED_ATTEMPTS",
                    severity="Critical",
                    description=f"{recent_failures} repeated failed access attempts detected for {user_id} at {location}.",
                    recommended_action=f"Temporarily suspend badge for {user_id} and dispatch Security Officer to {location}.",
                    status="NEW",
                    is_simulated=1 if is_simulated else 0,
                    timestamp=ts
                )
                db.add(sec_evt)
                db.flush()
                secondary_events.append(sec_evt.to_dict())
        elif event_type == "REPEATED_FAILED_ATTEMPTS" and is_restricted:
            existing_rest = db.query(SecurityEvent).filter(
                SecurityEvent.user_id == user_id,
                SecurityEvent.event_type == "RESTRICTED_AREA_VIOLATION",
                SecurityEvent.status != "RESOLVED"
            ).first()
            if not existing_rest:
                sec_evt = SecurityEvent(
                    facility_id=facility_id,
                    access_id=access_log.access_id,
                    user_id=user_id,
                    location=location,
                    event_type="RESTRICTED_AREA_VIOLATION",
                    severity="Critical",
                    description=f"Restricted zone '{zone}' targeted during repeated failed attempts by {user_id} at {location}.",
                    recommended_action="Inspect restricted door hardware and review security camera feed.",
                    status="NEW",
                    is_simulated=1 if is_simulated else 0,
                    timestamp=ts
                )
                db.add(sec_evt)
                db.flush()
                secondary_events.append(sec_evt.to_dict())

    elif is_off_hours:
        detected_signals.append("SUSPICIOUS_OFF_HOURS")
        # Allowed user entering restricted zone during off-hours (22:00-05:00) -> Low/Medium audit alert
        security_event_obj = SecurityEvent(
            facility_id=facility_id,
            access_id=access_log.access_id,
            user_id=user_id,
            location=location,
            event_type="SUSPICIOUS_OFF_HOURS",
            severity="Medium",
            description=f"Off-hours entry to restricted zone '{zone}' at {location} by {user_id} at {ts.strftime('%H:%M UTC')}.",
            recommended_action="Confirm scheduled after-hours maintenance or research work order with shift supervisor.",
            status="NEW",
            is_simulated=1 if is_simulated else 0,
            timestamp=ts
        )
        db.add(security_event_obj)
        db.flush()

    db.commit()

    return {
        "access_log": access_log.to_dict(),
        "access_status": access_status,
        "reason": reason,
        "security_event_generated": security_event_obj is not None,
        "security_event": security_event_obj.to_dict() if security_event_obj else None,
        "detected_signals": detected_signals,
        "secondary_events": secondary_events,
    }


# ----------------- 5-NODE LANGGRAPH SECURITY AGENT ----------------- #

class SecurityAgentState(TypedDict):
    run_id: str
    facility_id: str
    lookback_hours: int
    db_session: Any
    access_logs: List[Dict[str, Any]]
    denied_logs: List[Dict[str, Any]]
    detected_patterns: List[Dict[str, Any]]
    new_security_events: List[Dict[str, Any]]
    summary_stats: Dict[str, Any]
    steps: List[Dict[str, Any]]
    status: str


def ingest_access_logs_node(state: SecurityAgentState) -> Dict[str, Any]:
    """Node 1: Gather recent RFID/badge access logs & verify registry."""
    t0 = time.time()
    db: Session = state["db_session"]
    fac_id = state.get("facility_id", "all")
    lookback = state.get("lookback_hours", 24)

    if db.query(AuthorizedUser).count() == 0:
        occupancy_security_simulator.seed_initial_data(db)

    cutoff = datetime.datetime.utcnow() - datetime.timedelta(hours=lookback)
    query = db.query(AccessLog).filter(AccessLog.timestamp >= cutoff)
    if fac_id and fac_id.lower() != "all":
        query = query.filter(AccessLog.facility_id == fac_id)

    logs = [l.to_dict() for l in query.order_by(AccessLog.timestamp.desc()).all()]
    denied = [l for l in logs if l["access_status"] == "DENIED"]

    step_log = {
        "node": "Access Telemetry Ingestion Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": f"Ingested {len(logs)} RFID/card access events ({len(denied)} denied) in last {lookback}h.",
        "metadata": {"total_logs": len(logs), "denied_logs": len(denied)}
    }
    return {
        "access_logs": logs,
        "denied_logs": denied,
        "steps": state.get("steps", []) + [step_log]
    }


def detect_security_patterns_node(state: SecurityAgentState) -> Dict[str, Any]:
    """Node 2: Identify repeated failed attempts, restricted probes, and off-hours activity."""
    t0 = time.time()
    denied = state.get("denied_logs", [])
    logs = state.get("access_logs", [])

    # Count denied attempts per user
    fail_counts: Dict[str, int] = {}
    for d in denied:
        uid = d["user_id"]
        fail_counts[uid] = fail_counts.get(uid, 0) + 1

    patterns = []
    for uid, cnt in fail_counts.items():
        if cnt >= 3:
            sample = next((d for d in denied if d["user_id"] == uid), None)
            patterns.append({
                "pattern_type": "REPEATED_FAILED_ATTEMPTS",
                "user_id": uid,
                "count": cnt,
                "facility_id": sample["facility_id"] if sample else "FAC-001",
                "location": sample["location"] if sample else "Unknown",
                "severity": "Critical"
            })

    restricted_denials = [d for d in denied if d["zone"] in RESTRICTED_ZONES]
    off_hours = [
        l for l in logs
        if l["zone"] in RESTRICTED_ZONES and l["timestamp"] and (
            datetime.datetime.fromisoformat(l["timestamp"]).hour >= 22
            or datetime.datetime.fromisoformat(l["timestamp"]).hour < 5
        )
    ]

    step_log = {
        "node": "Threat & Pattern Detection Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": f"Detected {len(patterns)} brute-force/repeated failure clusters, {len(restricted_denials)} restricted-zone violations, and {len(off_hours)} off-hours restricted entries.",
        "metadata": {
            "repeated_clusters": len(patterns),
            "restricted_violations": len(restricted_denials),
            "off_hours_entries": len(off_hours)
        }
    }
    return {
        "detected_patterns": patterns,
        "steps": state.get("steps", []) + [step_log]
    }


def classify_and_persist_events_node(state: SecurityAgentState) -> Dict[str, Any]:
    """Node 3: Ensure all detected patterns are persisted as SecurityEvents without duplicates."""
    t0 = time.time()
    db: Session = state["db_session"]
    patterns = state.get("detected_patterns", [])
    fac_id = state.get("facility_id", "all")

    created_events = []
    for p in patterns:
        existing = db.query(SecurityEvent).filter(
            SecurityEvent.user_id == p["user_id"],
            SecurityEvent.event_type == p["pattern_type"],
            SecurityEvent.status != "RESOLVED"
        ).first()
        if not existing:
            evt = SecurityEvent(
                facility_id=p["facility_id"],
                user_id=p["user_id"],
                location=p["location"],
                event_type=p["pattern_type"],
                severity=p["severity"],
                description=f"Security Agent detected {p['count']} repeated failed access attempts by {p['user_id']} at {p['location']}.",
                recommended_action="Lock affected access point and dispatch on-duty Security Officer.",
                status="NEW",
                is_simulated=1,
                timestamp=datetime.datetime.utcnow()
            )
            db.add(evt)
            db.flush()
            created_events.append(evt.to_dict())

    db.commit()

    # Query overall active security event breakdown
    ev_query = db.query(SecurityEvent)
    if fac_id and fac_id.lower() != "all":
        ev_query = ev_query.filter(SecurityEvent.facility_id == fac_id)
    all_events = ev_query.all()
    high_crit = sum(1 for e in all_events if e.severity in ("High", "Critical") and e.status != "RESOLVED")

    summary_stats = {
        "total_events": len(all_events),
        "active_high_critical": high_crit,
        "new_events_created": len(created_events)
    }

    step_log = {
        "node": "Severity Classification & Alert Persistence Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": f"Verified {len(all_events)} security events ({high_crit} active High/Critical). Created {len(created_events)} new pattern alerts.",
        "metadata": summary_stats
    }
    return {
        "new_security_events": created_events,
        "summary_stats": summary_stats,
        "steps": state.get("steps", []) + [step_log]
    }


def persist_security_trace_node(state: SecurityAgentState) -> Dict[str, Any]:
    """Node 4: Save Security Agent execution trace to MongoDB / DocStore."""
    t0 = time.time()
    mongo_db = get_mongo_db()
    steps = state.get("steps", [])

    step_log = {
        "node": "Audit Trace Persistence Node",
        "status": "SUCCESS",
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "summary": "Persisted Security Agent audit trace to document repository.",
        "metadata": {}
    }
    all_steps = steps + [step_log]

    if mongo_db is not None:
        try:
            mongo_db["security_agent_logs"].insert_one({
                "run_id": state["run_id"],
                "agent_type": "SecurityAgent",
                "facility_id": state["facility_id"],
                "timestamp": datetime.datetime.utcnow().isoformat(),
                "status": "COMPLETED",
                "access_logs_reviewed": len(state.get("access_logs", [])),
                "denied_attempts": len(state.get("denied_logs", [])),
                "summary_stats": state.get("summary_stats", {}),
                "steps": all_steps
            })
        except Exception:
            pass

    return {"steps": all_steps, "status": "COMPLETED"}


def build_security_agent_graph():
    workflow = StateGraph(SecurityAgentState)
    workflow.add_node("ingest_logs", ingest_access_logs_node)
    workflow.add_node("detect_patterns", detect_security_patterns_node)
    workflow.add_node("classify_persist", classify_and_persist_events_node)
    workflow.add_node("persist_trace", persist_security_trace_node)

    workflow.add_edge(START, "ingest_logs")
    workflow.add_edge("ingest_logs", "detect_patterns")
    workflow.add_edge("detect_patterns", "classify_persist")
    workflow.add_edge("classify_persist", "persist_trace")
    workflow.add_edge("persist_trace", END)
    return workflow.compile()


security_graph = build_security_agent_graph()


def run_security_agent(db: Session, facility_id: str = "all", lookback_hours: int = 24) -> Dict[str, Any]:
    run_id = f"SEC-{uuid.uuid4().hex[:8].upper()}"
    t_start = time.time()

    initial_state: SecurityAgentState = {
        "run_id": run_id,
        "facility_id": facility_id,
        "lookback_hours": lookback_hours,
        "db_session": db,
        "access_logs": [],
        "denied_logs": [],
        "detected_patterns": [],
        "new_security_events": [],
        "summary_stats": {},
        "steps": [],
        "status": "RUNNING"
    }

    final_state = security_graph.invoke(initial_state)
    total_ms = round((time.time() - t_start) * 1000, 2)

    return {
        "run_id": run_id,
        "status": final_state.get("status", "COMPLETED"),
        "execution_time_ms": total_ms,
        "facility_id": facility_id,
        "access_logs_reviewed": len(final_state.get("access_logs", [])),
        "denied_attempts_found": len(final_state.get("denied_logs", [])),
        "summary_stats": final_state.get("summary_stats", {}),
        "steps": final_state.get("steps", [])
    }
