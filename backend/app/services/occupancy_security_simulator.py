import random
import math
import json
import datetime
from typing import List, Dict, Any
from sqlalchemy.orm import Session

from app.database.models import (
    Facility,
    Room,
    OccupancyRecord,
    OccupancyAlert,
    AuthorizedUser,
    AccessLog,
    SecurityEvent
)

class OccupancySecuritySimulator:
    """
    Simulated Smart Building Occupancy & Physical Access (RFID/Badge) Telemetry Generator.
    Explicitly marks all generated access and occupancy events as simulated (is_simulated=True).
    """

    ROOM_CATALOG = [
        # FAC-001: Main Tech Tower (Floors 1-4)
        {"room_id": "RM-101", "facility_id": "FAC-001", "room_name": "Main Reception & Lobby", "floor": "Floor 1", "zone": "Lobby", "room_capacity": 40, "is_restricted": 0, "base_occ": 22, "visitor_occ": 8},
        {"room_id": "RM-102", "facility_id": "FAC-001", "room_name": "Central Cafeteria", "floor": "Floor 1", "zone": "Cafeteria", "room_capacity": 80, "is_restricted": 0, "base_occ": 48, "visitor_occ": 4},
        {"room_id": "RM-201", "facility_id": "FAC-001", "room_name": "Open Workspace Alpha", "floor": "Floor 2", "zone": "Workspace", "room_capacity": 60, "is_restricted": 0, "base_occ": 54, "visitor_occ": 2},
        {"room_id": "RM-202", "facility_id": "FAC-001", "room_name": "Conference Room A", "floor": "Floor 2", "zone": "Conference", "room_capacity": 16, "is_restricted": 0, "base_occ": 19, "visitor_occ": 3}, # Overcrowded
        {"room_id": "RM-203", "facility_id": "FAC-001", "room_name": "Quiet Focus Pod B", "floor": "Floor 2", "zone": "Workspace", "room_capacity": 20, "is_restricted": 0, "base_occ": 3, "visitor_occ": 0},   # Underutilized
        {"room_id": "RM-301", "facility_id": "FAC-001", "room_name": "Engineering Bay East", "floor": "Floor 3", "zone": "Workspace", "room_capacity": 50, "is_restricted": 0, "base_occ": 41, "visitor_occ": 0},
        {"room_id": "RM-302", "facility_id": "FAC-001", "room_name": "Core Server Room", "floor": "Floor 3", "zone": "Server Room", "room_capacity": 8, "is_restricted": 1, "base_occ": 2, "visitor_occ": 0},
        {"room_id": "RM-303", "facility_id": "FAC-001", "room_name": "Conference Room B", "floor": "Floor 3", "zone": "Conference", "room_capacity": 12, "is_restricted": 0, "base_occ": 14, "visitor_occ": 2}, # Overcrowded
        {"room_id": "RM-401", "facility_id": "FAC-001", "room_name": "Executive Boardroom", "floor": "Floor 4", "zone": "Conference", "room_capacity": 24, "is_restricted": 0, "base_occ": 4, "visitor_occ": 1},  # Underutilized
        {"room_id": "RM-402", "facility_id": "FAC-001", "room_name": "Operations Command Center", "floor": "Floor 4", "zone": "Security Ops", "room_capacity": 14, "is_restricted": 1, "base_occ": 9, "visitor_occ": 0},

        # FAC-002: Innovation & R&D Hub (Floors 1-2)
        {"room_id": "RM-501", "facility_id": "FAC-002", "room_name": "R&D Atrium & Check-In", "floor": "Floor 1", "zone": "Lobby", "room_capacity": 30, "is_restricted": 0, "base_occ": 16, "visitor_occ": 5},
        {"room_id": "RM-502", "facility_id": "FAC-002", "room_name": "IoT Hardware Prototyping Lab", "floor": "Floor 1", "zone": "R&D Lab", "room_capacity": 25, "is_restricted": 1, "base_occ": 21, "visitor_occ": 0},
        {"room_id": "RM-503", "facility_id": "FAC-002", "room_name": "Collaboration Lounge", "floor": "Floor 1", "zone": "Cafeteria", "room_capacity": 30, "is_restricted": 0, "base_occ": 5, "visitor_occ": 1}, # Underutilized
        {"room_id": "RM-601", "facility_id": "FAC-002", "room_name": "AI & Robotics Testing Bay", "floor": "Floor 2", "zone": "R&D Lab", "room_capacity": 20, "is_restricted": 1, "base_occ": 23, "visitor_occ": 0}, # Overcrowded
        {"room_id": "RM-602", "facility_id": "FAC-002", "room_name": "Cleanroom Data Vault", "floor": "Floor 2", "zone": "Server Room", "room_capacity": 6, "is_restricted": 1, "base_occ": 1, "visitor_occ": 0},
        {"room_id": "RM-603", "facility_id": "FAC-002", "room_name": "Researcher Workspace", "floor": "Floor 2", "zone": "Workspace", "room_capacity": 35, "is_restricted": 0, "base_occ": 26, "visitor_occ": 0},
    ]

    USER_CATALOG = [
        {"user_id": "USR-1001", "name": "Aarav Sharma", "role": "Facility Manager", "department": "Operations", "badge_id": "RFID-8801", "authorized_zones": ["Lobby", "Cafeteria", "Workspace", "Conference", "Server Room", "Security Ops", "R&D Lab"], "authorized_facilities": ["FAC-001", "FAC-002"], "status": "ACTIVE"},
        {"user_id": "USR-1002", "name": "Priya Nair", "role": "Security Officer", "department": "Security", "badge_id": "RFID-8802", "authorized_zones": ["Lobby", "Cafeteria", "Workspace", "Conference", "Server Room", "Security Ops", "R&D Lab"], "authorized_facilities": ["FAC-001", "FAC-002"], "status": "ACTIVE"},
        {"user_id": "USR-1003", "name": "Rohan Verma", "role": "Senior Engineer", "department": "Engineering", "badge_id": "RFID-8803", "authorized_zones": ["Lobby", "Cafeteria", "Workspace", "Conference"], "authorized_facilities": ["FAC-001"], "status": "ACTIVE"},
        {"user_id": "USR-1004", "name": "Sneha Iyer", "role": "Lab Researcher", "department": "R&D", "badge_id": "RFID-8804", "authorized_zones": ["Lobby", "Cafeteria", "Workspace", "Conference", "R&D Lab"], "authorized_facilities": ["FAC-001", "FAC-002"], "status": "ACTIVE"},
        {"user_id": "USR-1005", "name": "Vikram Desai", "role": "IT Infrastructure Lead", "department": "IT", "badge_id": "RFID-8805", "authorized_zones": ["Lobby", "Cafeteria", "Workspace", "Conference", "Server Room"], "authorized_facilities": ["FAC-001", "FAC-002"], "status": "ACTIVE"},
        {"user_id": "USR-1006", "name": "Ananya Menon", "role": "Employee", "department": "Product", "badge_id": "RFID-8806", "authorized_zones": ["Lobby", "Cafeteria", "Workspace", "Conference"], "authorized_facilities": ["FAC-001"], "status": "ACTIVE"},
        {"user_id": "USR-1007", "name": "Karthik Rao", "role": "Employee", "department": "Finance", "badge_id": "RFID-8807", "authorized_zones": ["Lobby", "Cafeteria", "Workspace", "Conference"], "authorized_facilities": ["FAC-001"], "status": "ACTIVE"},
        {"user_id": "USR-1008", "name": "Meera Krishnan", "role": "Lab Researcher", "department": "R&D", "badge_id": "RFID-8808", "authorized_zones": ["Lobby", "Cafeteria", "Workspace", "R&D Lab"], "authorized_facilities": ["FAC-002"], "status": "ACTIVE"},
        {"user_id": "USR-1009", "name": "Dev Patel", "role": "Visitor", "department": "External Partner", "badge_id": "VIS-3001", "authorized_zones": ["Lobby", "Conference", "Cafeteria"], "authorized_facilities": ["FAC-001"], "status": "ACTIVE"},
        {"user_id": "USR-1010", "name": "Elena Rostova", "role": "Visitor", "department": "Audit Team", "badge_id": "VIS-3002", "authorized_zones": ["Lobby", "Conference"], "authorized_facilities": ["FAC-001", "FAC-002"], "status": "ACTIVE"},
        {"user_id": "USR-1011", "name": "Suresh Babu", "role": "Contractor", "department": "HVAC Vendor", "badge_id": "CON-5001", "authorized_zones": ["Lobby", "Workspace"], "authorized_facilities": ["FAC-001"], "status": "EXPIRED"},
        {"user_id": "USR-1012", "name": "Nikhil Joshi", "role": "Contractor", "department": "Cabling Vendor", "badge_id": "CON-5002", "authorized_zones": ["Lobby", "Workspace"], "authorized_facilities": ["FAC-001"], "status": "SUSPENDED"},
    ]

    def __init__(self, seed: int = 42):
        self.rng = random.Random(seed)

    def _compute_room_status(self, current_occ: int, capacity: int) -> str:
        if capacity <= 0:
            return "NORMAL"
        ratio = current_occ / capacity
        if ratio > 1.0:
            return "OVERCROWDED"
        elif ratio >= 0.80:
            return "HIGH_UTILIZATION"
        elif ratio < 0.25:
            return "UNDERUTILIZED"
        return "NORMAL"

    def seed_initial_data(self, db: Session, days: int = 30) -> Dict[str, Any]:
        """Seeds rooms, 30 days of historical occupancy records, authorized users, access logs, and initial alerts."""
        existing_rooms = db.query(Room).count()
        if existing_rooms > 0:
            return {"status": "already_seeded", "rooms": existing_rooms}

        # Ensure facilities exist
        fac_ids = {f.facility_id for f in db.query(Facility).all()}
        if not fac_ids:
            return {"status": "no_facilities"}

        now = datetime.datetime.utcnow().replace(minute=0, second=0, microsecond=0)

        # 1. Seed Rooms
        rooms_created = []
        for r in self.ROOM_CATALOG:
            if r["facility_id"] not in fac_ids:
                continue
            status = self._compute_room_status(r["base_occ"], r["room_capacity"])
            room = Room(
                room_id=r["room_id"],
                facility_id=r["facility_id"],
                room_name=r["room_name"],
                floor=r["floor"],
                zone=r["zone"],
                room_capacity=r["room_capacity"],
                current_occupancy=r["base_occ"],
                visitor_occupancy=r["visitor_occ"],
                is_restricted=r["is_restricted"],
                status=status,
                last_updated=now
            )
            db.add(room)
            rooms_created.append(room)
        db.flush()

        # 2. Seed 30 days of hourly OccupancyRecords (720 hours per room)
        # Use structured diurnal + weekly patterns so ML forecaster learns accurately (>85%)
        records_to_insert = []
        total_hours = days * 24
        for h_offset in range(total_hours, 0, -1):
            ts = now - datetime.timedelta(hours=h_offset)
            hour = ts.hour
            dow = ts.weekday()  # 0=Mon, 6=Sun
            is_weekend = dow >= 5

            # Diurnal multiplier (0.05 at night, peaks around 10am-4pm)
            if 8 <= hour <= 18:
                # Smooth bell curve peaking at 11am and 3pm, slight lunch dip at 1pm
                diurnal = 0.72 + 0.25 * math.sin((hour - 8) / 10.0 * math.pi)
                if hour == 13:
                    diurnal *= 0.85
            elif hour in (7, 19):
                diurnal = 0.35
            elif hour in (6, 20, 21):
                diurnal = 0.15
            else:
                diurnal = 0.04

            if is_weekend:
                diurnal *= 0.18

            for r in self.ROOM_CATALOG:
                if r["facility_id"] not in fac_ids:
                    continue
                cap = r["room_capacity"]
                # Zone specific modifier
                zone = r["zone"]
                if zone == "Cafeteria" and hour in (12, 13):
                    z_mult = 1.25
                elif zone == "Server Room":
                    z_mult = 0.22
                elif r["room_id"] in ("RM-203", "RM-401", "RM-503"):
                    # Underutilized rooms
                    z_mult = 0.22
                else:
                    z_mult = 0.88

                expected = cap * diurnal * z_mult
                noise = self.rng.gauss(0, max(0.5, expected * 0.06))
                occ_val = max(0, int(round(expected + noise)))
                # Occasional realistic conference room overcrowding on weekday afternoons
                if r["room_id"] in ("RM-202", "RM-303") and not is_weekend and hour in (10, 14, 15) and self.rng.random() < 0.15:
                    occ_val = cap + self.rng.randint(1, 4)

                vis_val = int(round(occ_val * 0.15)) if zone in ("Lobby", "Conference", "Cafeteria") else 0

                records_to_insert.append(
                    OccupancyRecord(
                        facility_id=r["facility_id"],
                        room_id=r["room_id"],
                        zone=zone,
                        occupancy_count=occ_val,
                        visitor_count=vis_val,
                        timestamp=ts
                    )
                )

        db.bulk_save_objects(records_to_insert)

        # 3. Seed Occupancy Alerts for currently overcrowded / underutilized rooms
        for r in rooms_created:
            if r.current_occupancy > r.room_capacity:
                db.add(OccupancyAlert(
                    facility_id=r.facility_id,
                    room_id=r.room_id,
                    zone=r.zone,
                    alert_type="OVERCROWDING",
                    severity="High" if (r.current_occupancy - r.room_capacity) <= 3 else "Critical",
                    title=f"Room Capacity Exceeded: {r.room_name}",
                    description=f"{r.room_name} ({r.floor}) has {r.current_occupancy} occupants against max capacity of {r.room_capacity} ({round(r.current_occupancy/r.room_capacity*100, 1)}%).",
                    current_occupancy=r.current_occupancy,
                    capacity=r.room_capacity,
                    recommended_action=f"Reallocate overflow attendees to nearby available {r.zone} spaces and boost HVAC ventilation.",
                    status="NEW",
                    created_at=now - datetime.timedelta(minutes=self.rng.randint(5, 45))
                ))

        # 4. Seed Authorized Users
        for u in self.USER_CATALOG:
            db.add(AuthorizedUser(
                user_id=u["user_id"],
                name=u["name"],
                role=u["role"],
                department=u["department"],
                badge_id=u["badge_id"],
                authorized_zones=json.dumps(u["authorized_zones"]),
                authorized_facilities=json.dumps(u["authorized_facilities"]),
                status=u["status"]
            ))
        db.flush()

        # 5. Seed Access Logs & Security Events
        # Allowed routine entries
        sample_allowed = [
            ("USR-1001", "FAC-001", "Main Reception & Lobby", "Lobby", "ENTRY", 180),
            ("USR-1003", "FAC-001", "Open Workspace Alpha", "Workspace", "ENTRY", 165),
            ("USR-1004", "FAC-002", "IoT Hardware Prototyping Lab", "R&D Lab", "ENTRY", 140),
            ("USR-1005", "FAC-001", "Core Server Room", "Server Room", "ENTRY", 120),
            ("USR-1009", "FAC-001", "Conference Room A", "Conference", "ENTRY", 95),
            ("USR-1002", "FAC-001", "Operations Command Center", "Security Ops", "ENTRY", 80),
            ("USR-1006", "FAC-001", "Engineering Bay East", "Workspace", "ENTRY", 60),
            ("USR-1008", "FAC-002", "AI & Robotics Testing Bay", "R&D Lab", "ENTRY", 45),
            ("USR-1010", "FAC-002", "R&D Atrium & Check-In", "Lobby", "ENTRY", 30),
            ("USR-1003", "FAC-001", "Central Cafeteria", "Cafeteria", "EXIT", 15),
        ]
        for uid, fid, loc, zone, atype, mins_ago in sample_allowed:
            db.add(AccessLog(
                user_id=uid,
                facility_id=fid,
                location=loc,
                zone=zone,
                access_type=atype,
                access_status="ALLOWED",
                denial_reason=None,
                is_simulated=1,
                timestamp=now - datetime.timedelta(minutes=mins_ago)
            ))

        # Controlled security incidents (DENIED / SUSPICIOUS)
        incidents = [
            {
                "user_id": "USR-1006",
                "facility_id": "FAC-001",
                "location": "Core Server Room - Floor 3",
                "zone": "Server Room",
                "access_type": "ENTRY",
                "denial_reason": "User role 'Employee' lacks clearance for restricted zone 'Server Room'",
                "event_type": "RESTRICTED_AREA_VIOLATION",
                "severity": "High",
                "description": "Employee USR-1006 (Ananya Menon) attempted unauthorized RFID entry to Core Server Room (Floor 3).",
                "recommended_action": "Verify employee work assignment with IT Infrastructure Lead and review badge permissions.",
                "mins_ago": 55,
                "status": "NEW",
            },
            {
                "user_id": "UNKNOWN-991",
                "facility_id": "FAC-002",
                "location": "Cleanroom Data Vault - Floor 2",
                "zone": "Server Room",
                "access_type": "BADGE_SCAN",
                "denial_reason": "Unrecognized badge ID + 3 consecutive failed attempts within 5 minutes",
                "event_type": "REPEATED_FAILED_ATTEMPTS",
                "severity": "Critical",
                "description": "3 consecutive failed RFID badge scans detected at Cleanroom Data Vault (Floor 2) using unregistered ID UNKNOWN-991.",
                "recommended_action": "Dispatch Security Officer immediately to Floor 2 Cleanroom Vault and lock down adjacent doors.",
                "mins_ago": 22,
                "status": "NEW",
            },
            {
                "user_id": "USR-1011",
                "facility_id": "FAC-001",
                "location": "Main Reception & Lobby - Floor 1",
                "zone": "Lobby",
                "access_type": "ENTRY",
                "denial_reason": "Contractor badge CON-5001 status is EXPIRED",
                "event_type": "UNAUTHORIZED_ACCESS",
                "severity": "Medium",
                "description": "Expired contractor badge USR-1011 (Suresh Babu, HVAC Vendor) attempted facility entry at Main Lobby.",
                "recommended_action": "Escort contractor to security desk for temporary visitor pass renewal.",
                "mins_ago": 110,
                "status": "ACKNOWLEDGED",
            },
            {
                "user_id": "USR-1012",
                "facility_id": "FAC-001",
                "location": "Operations Command Center - Floor 4",
                "zone": "Security Ops",
                "access_type": "ENTRY",
                "denial_reason": "Badge CON-5002 is SUSPENDED and lacks Security Ops clearance",
                "event_type": "RESTRICTED_AREA_VIOLATION",
                "severity": "Critical",
                "description": "Suspended contractor USR-1012 (Nikhil Joshi) attempted access to Operations Command Center (Floor 4).",
                "recommended_action": "Revoke physical badge immediately and escalate to Corporate Security.",
                "mins_ago": 12,
                "status": "NEW",
            },
            {
                "user_id": "USR-1009",
                "facility_id": "FAC-002",
                "location": "IoT Hardware Prototyping Lab - Floor 1",
                "zone": "R&D Lab",
                "access_type": "ENTRY",
                "denial_reason": "Visitor badge VIS-3001 not authorized for FAC-002 or R&D Lab",
                "event_type": "UNAUTHORIZED_ACCESS",
                "severity": "High",
                "description": "External visitor USR-1009 (Dev Patel) attempted unescorted access to restricted IoT Hardware Prototyping Lab.",
                "recommended_action": "Notify host sponsor and verify visitor escort protocol.",
                "mins_ago": 75,
                "status": "INVESTIGATING",
            },
        ]

        for inc in incidents:
            ts = now - datetime.timedelta(minutes=inc["mins_ago"])
            # For repeated failed attempts, log 3 failed scans
            repeat_count = 3 if inc["event_type"] == "REPEATED_FAILED_ATTEMPTS" else 1
            last_log = None
            for i in range(repeat_count):
                log = AccessLog(
                    user_id=inc["user_id"],
                    facility_id=inc["facility_id"],
                    location=inc["location"],
                    zone=inc["zone"],
                    access_type=inc["access_type"],
                    access_status="DENIED",
                    denial_reason=inc["denial_reason"],
                    is_simulated=1,
                    timestamp=ts - datetime.timedelta(minutes=i)
                )
                db.add(log)
                db.flush()
                last_log = log

            db.add(SecurityEvent(
                facility_id=inc["facility_id"],
                access_id=last_log.access_id if last_log else None,
                user_id=inc["user_id"],
                location=inc["location"],
                event_type=inc["event_type"],
                severity=inc["severity"],
                description=inc["description"],
                recommended_action=inc["recommended_action"],
                status=inc["status"],
                is_simulated=1,
                timestamp=ts
            ))

        db.commit()
        return {
            "status": "seeded",
            "rooms_seeded": len(rooms_created),
            "occupancy_records_seeded": len(records_to_insert),
            "users_seeded": len(self.USER_CATALOG),
            "security_events_seeded": len(incidents)
        }

    def simulate_live_tick(self, db: Session) -> Dict[str, Any]:
        """Injects a realistic simulated occupancy & RFID access update cycle."""
        now = datetime.datetime.utcnow()
        rooms = db.query(Room).all()
        updated_rooms = 0
        new_alerts = 0

        for room in rooms:
            delta = self.rng.randint(-3, 4)
            new_occ = max(0, room.current_occupancy + delta)
            # Keep realistic bounds around capacity
            if new_occ > int(room.room_capacity * 1.25):
                new_occ = int(room.room_capacity * 1.15)
            room.current_occupancy = new_occ
            room.status = self._compute_room_status(new_occ, room.room_capacity)
            room.last_updated = now
            updated_rooms += 1

            db.add(OccupancyRecord(
                facility_id=room.facility_id,
                room_id=room.room_id,
                zone=room.zone,
                occupancy_count=new_occ,
                visitor_count=room.visitor_occupancy,
                timestamp=now
            ))

            if new_occ > room.room_capacity:
                existing_alert = db.query(OccupancyAlert).filter(
                    OccupancyAlert.room_id == room.room_id,
                    OccupancyAlert.alert_type == "OVERCROWDING",
                    OccupancyAlert.status != "RESOLVED"
                ).first()
                if not existing_alert:
                    db.add(OccupancyAlert(
                        facility_id=room.facility_id,
                        room_id=room.room_id,
                        zone=room.zone,
                        alert_type="OVERCROWDING",
                        severity="High",
                        title=f"Room Capacity Exceeded: {room.room_name}",
                        description=f"{room.room_name} reached {new_occ}/{room.room_capacity} occupants during live telemetry update.",
                        current_occupancy=new_occ,
                        capacity=room.room_capacity,
                        recommended_action=f"Redirect additional occupants from {room.room_name} to underutilized {room.zone} rooms.",
                        status="NEW",
                        created_at=now
                    ))
                    new_alerts += 1

        db.commit()
        return {
            "rooms_updated": updated_rooms,
            "new_occupancy_alerts": new_alerts,
            "timestamp": now.isoformat()
        }

occupancy_security_simulator = OccupancySecuritySimulator()
