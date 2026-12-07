import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Index, Text
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class Facility(Base):
    __tablename__ = "facilities"

    facility_id = Column(String(50), primary_key=True, index=True)
    facility_name = Column(String(100), nullable=False)
    facility_type = Column(String(50), nullable=False)  # e.g., Commercial Office, R&D Lab
    location = Column(String(150), nullable=False)

    # Relationships
    meters = relationship("EnergyMeter", back_populates="facility", cascade="all, delete-orphan")
    alerts = relationship("EnergyAlert", back_populates="facility", cascade="all, delete-orphan")
    assets = relationship("Asset", back_populates="facility", cascade="all, delete-orphan")
    rooms = relationship("Room", back_populates="facility", cascade="all, delete-orphan")
    occupancy_records = relationship("OccupancyRecord", back_populates="facility", cascade="all, delete-orphan")
    occupancy_alerts = relationship("OccupancyAlert", back_populates="facility", cascade="all, delete-orphan")
    access_logs = relationship("AccessLog", back_populates="facility", cascade="all, delete-orphan")
    security_events = relationship("SecurityEvent", back_populates="facility", cascade="all, delete-orphan")
    cost_records = relationship("CostRecord", back_populates="facility", cascade="all, delete-orphan")
    cost_recommendations = relationship("CostOptimizationRecommendation", back_populates="facility", cascade="all, delete-orphan")
    health_scores = relationship("FacilityHealthScore", back_populates="facility", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "facility_id": self.facility_id,
            "facility_name": self.facility_name,
            "facility_type": self.facility_type,
            "location": self.location,
        }


class EnergyMeter(Base):
    __tablename__ = "energy_meters"

    meter_id = Column(String(50), primary_key=True, index=True)
    facility_id = Column(String(50), ForeignKey("facilities.facility_id", ondelete="CASCADE"), nullable=False, index=True)
    floor = Column(String(20), nullable=False, index=True)
    meter_type = Column(String(50), nullable=False)  # Main, HVAC, Lighting, Equipment
    status = Column(String(20), default="ACTIVE", nullable=False)  # ACTIVE, MAINTENANCE, OFFLINE

    # Relationships
    facility = relationship("Facility", back_populates="meters")
    usage_records = relationship("EnergyUsage", back_populates="meter", cascade="all, delete-orphan")
    alerts = relationship("EnergyAlert", back_populates="meter", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "meter_id": self.meter_id,
            "facility_id": self.facility_id,
            "floor": self.floor,
            "meter_type": self.meter_type,
            "status": self.status,
        }


class EnergyUsage(Base):
    __tablename__ = "energy_usage"

    energy_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    meter_id = Column(String(50), ForeignKey("energy_meters.meter_id", ondelete="CASCADE"), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    electricity_usage = Column(Float, nullable=False)  # in kWh
    water_usage = Column(Float, nullable=False)        # in Litres
    hvac_usage = Column(Float, nullable=False)         # in kWh
    lighting_usage = Column(Float, nullable=False)     # in kWh
    equipment_usage = Column(Float, nullable=False)    # in kWh
    temperature = Column(Float, nullable=False)        # in Celsius

    # Relationships
    meter = relationship("EnergyMeter", back_populates="usage_records")

    __table_args__ = (
        Index("idx_usage_meter_timestamp", "meter_id", "timestamp"),
    )

    def to_dict(self):
        return {
            "energy_id": self.energy_id,
            "meter_id": self.meter_id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "electricity_usage": round(self.electricity_usage, 2),
            "water_usage": round(self.water_usage, 2),
            "hvac_usage": round(self.hvac_usage, 2),
            "lighting_usage": round(self.lighting_usage, 2),
            "equipment_usage": round(self.equipment_usage, 2),
            "temperature": round(self.temperature, 1),
        }


class EnergyAlert(Base):
    __tablename__ = "energy_alerts"

    alert_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    facility_id = Column(String(50), ForeignKey("facilities.facility_id", ondelete="CASCADE"), nullable=False, index=True)
    meter_id = Column(String(50), ForeignKey("energy_meters.meter_id", ondelete="CASCADE"), nullable=False, index=True)
    severity = Column(String(20), nullable=False, index=True)  # Low, Medium, High, Critical
    description = Column(String(255), nullable=False)
    actual_consumption = Column(Float, nullable=False)
    expected_consumption = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False, index=True)

    # Relationships
    facility = relationship("Facility", back_populates="alerts")
    meter = relationship("EnergyMeter", back_populates="alerts")
    recommendations = relationship("EnergyRecommendation", back_populates="alert", cascade="all, delete-orphan")

    def to_dict(self):
        deviation_pct = 0.0
        if self.expected_consumption > 0:
            deviation_pct = ((self.actual_consumption - self.expected_consumption) / self.expected_consumption) * 100

        return {
            "alert_id": self.alert_id,
            "facility_id": self.facility_id,
            "meter_id": self.meter_id,
            "severity": self.severity,
            "description": self.description,
            "actual_consumption": round(self.actual_consumption, 2),
            "expected_consumption": round(self.expected_consumption, 2),
            "deviation_pct": round(deviation_pct, 1),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class EnergyRecommendation(Base):
    __tablename__ = "energy_recommendations"

    recommendation_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    alert_id = Column(Integer, ForeignKey("energy_alerts.alert_id", ondelete="SET NULL"), nullable=True, index=True)
    recommendation = Column(String(255), nullable=False)
    priority = Column(String(20), nullable=False, index=True)  # Low, Medium, High, Critical
    estimated_energy_savings = Column(Float, nullable=False)   # kWh
    estimated_cost_savings = Column(Float, nullable=False)     # USD / currency
    status = Column(String(20), default="Pending", nullable=False)  # Pending, Implemented, In Review
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False, index=True)

    # Relationship
    alert = relationship("EnergyAlert", back_populates="recommendations")

    def to_dict(self):
        return {
            "recommendation_id": self.recommendation_id,
            "alert_id": self.alert_id,
            "recommendation": self.recommendation,
            "priority": self.priority,
            "estimated_energy_savings": round(self.estimated_energy_savings, 2),
            "estimated_cost_savings": round(self.estimated_cost_savings, 2),
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ============================================================================
# MILESTONE 2: PREDICTIVE MAINTENANCE SYSTEM MODELS
# ============================================================================

class Asset(Base):
    __tablename__ = "assets"

    asset_id = Column(String(50), primary_key=True, index=True)
    asset_name = Column(String(100), nullable=False)
    asset_type = Column(String(50), nullable=False, index=True)  # Chiller, AHU, Cooling Tower, Pump, Motor, Generator, Elevator, Electrical Panel
    facility_id = Column(String(50), ForeignKey("facilities.facility_id", ondelete="CASCADE"), nullable=False, index=True)
    floor = Column(String(20), nullable=False, index=True)
    installation_date = Column(DateTime, nullable=False)
    last_maintenance_date = Column(DateTime, nullable=False)
    next_scheduled_maintenance = Column(DateTime, nullable=False)
    operational_status = Column(String(20), default="OPERATIONAL", nullable=False, index=True)  # OPERATIONAL, WARNING, DEGRADED, CRITICAL, MAINTENANCE
    temperature = Column(Float, nullable=False)  # °C
    vibration = Column(Float, nullable=False)    # mm/s RMS
    pressure = Column(Float, nullable=False)     # PSI
    power_consumption = Column(Float, nullable=False)  # kW
    runtime_hours = Column(Float, default=0.0, nullable=False)
    health_score = Column(Float, default=95.0, nullable=False, index=True)  # 0-100
    failure_risk_pct = Column(Float, default=5.0, nullable=False, index=True)  # 0-100%
    maintenance_priority = Column(String(20), default="Low", nullable=False, index=True)  # Low, Medium, High, Critical
    predicted_failure_days = Column(Integer, default=180, nullable=False)
    notes = Column(String(255), nullable=True)

    # Relationships
    facility = relationship("Facility", back_populates="assets")
    sensor_readings = relationship("AssetSensorReading", back_populates="asset", cascade="all, delete-orphan", order_by="desc(AssetSensorReading.timestamp)")
    health_history = relationship("AssetHealthHistory", back_populates="asset", cascade="all, delete-orphan", order_by="desc(AssetHealthHistory.timestamp)")
    alerts = relationship("MaintenanceAlert", back_populates="asset", cascade="all, delete-orphan", order_by="desc(MaintenanceAlert.created_at)")
    schedules = relationship("MaintenanceSchedule", back_populates="asset", cascade="all, delete-orphan", order_by="desc(MaintenanceSchedule.scheduled_date)")
    predictions = relationship("MaintenancePrediction", back_populates="asset", cascade="all, delete-orphan", order_by="desc(MaintenancePrediction.predicted_at)")

    @property
    def asset_age_years(self) -> float:
        if not self.installation_date:
            return 1.0
        delta = datetime.datetime.utcnow() - self.installation_date
        return round(max(0.1, delta.days / 365.25), 1)

    def to_dict(self):
        return {
            "asset_id": self.asset_id,
            "asset_name": self.asset_name,
            "asset_type": self.asset_type,
            "facility_id": self.facility_id,
            "floor": self.floor,
            "installation_date": self.installation_date.isoformat() if self.installation_date else None,
            "last_maintenance_date": self.last_maintenance_date.isoformat() if self.last_maintenance_date else None,
            "next_scheduled_maintenance": self.next_scheduled_maintenance.isoformat() if self.next_scheduled_maintenance else None,
            "operational_status": self.operational_status,
            "temperature": round(self.temperature, 1),
            "vibration": round(self.vibration, 2),
            "pressure": round(self.pressure, 1),
            "power_consumption": round(self.power_consumption, 1),
            "runtime_hours": round(self.runtime_hours, 1),
            "asset_age_years": self.asset_age_years,
            "health_score": round(self.health_score, 1),
            "failure_risk_pct": round(self.failure_risk_pct, 1),
            "maintenance_priority": self.maintenance_priority,
            "predicted_failure_days": self.predicted_failure_days,
            "notes": self.notes,
        }


class AssetSensorReading(Base):
    __tablename__ = "asset_sensor_readings"

    reading_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    asset_id = Column(String(50), ForeignKey("assets.asset_id", ondelete="CASCADE"), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, nullable=False, index=True)
    temperature = Column(Float, nullable=False)
    vibration = Column(Float, nullable=False)
    pressure = Column(Float, nullable=False)
    power_consumption = Column(Float, nullable=False)
    runtime_hours = Column(Float, nullable=False)

    # Relationship
    asset = relationship("Asset", back_populates="sensor_readings")

    def to_dict(self):
        return {
            "reading_id": self.reading_id,
            "asset_id": self.asset_id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "temperature": round(self.temperature, 1),
            "vibration": round(self.vibration, 2),
            "pressure": round(self.pressure, 1),
            "power_consumption": round(self.power_consumption, 1),
            "runtime_hours": round(self.runtime_hours, 1),
        }


class AssetHealthHistory(Base):
    __tablename__ = "asset_health_history"

    history_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    asset_id = Column(String(50), ForeignKey("assets.asset_id", ondelete="CASCADE"), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, nullable=False, index=True)
    health_score = Column(Float, nullable=False)
    failure_risk_pct = Column(Float, nullable=False)
    contributing_factors = Column(String(500), nullable=True)  # JSON-formatted penalties description

    # Relationship
    asset = relationship("Asset", back_populates="health_history")

    def to_dict(self):
        return {
            "history_id": self.history_id,
            "asset_id": self.asset_id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "health_score": round(self.health_score, 1),
            "failure_risk_pct": round(self.failure_risk_pct, 1),
            "contributing_factors": self.contributing_factors,
        }


class MaintenanceAlert(Base):
    __tablename__ = "maintenance_alerts"

    alert_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    asset_id = Column(String(50), ForeignKey("assets.asset_id", ondelete="CASCADE"), nullable=False, index=True)
    facility_id = Column(String(50), nullable=False, index=True)
    floor = Column(String(20), nullable=False)
    title = Column(String(100), nullable=False)
    description = Column(String(500), nullable=False)
    severity = Column(String(20), nullable=False, index=True)  # Low, Medium, High, Critical
    sensor_readings = Column(String(500), nullable=True)       # JSON string with metrics
    recommended_action = Column(String(255), nullable=False)
    status = Column(String(20), default="NEW", nullable=False, index=True)  # NEW, ACKNOWLEDGED, RESOLVED
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False, index=True)
    resolved_at = Column(DateTime, nullable=True)

    # Relationship
    asset = relationship("Asset", back_populates="alerts")

    def to_dict(self):
        return {
            "alert_id": self.alert_id,
            "id": self.alert_id,
            "asset_id": self.asset_id,
            "asset_name": self.asset.asset_name if self.asset else self.asset_id,
            "asset_type": self.asset.asset_type if self.asset else "Equipment",
            "facility_id": self.facility_id,
            "floor": self.floor,
            "title": self.title,
            "description": self.description,
            "severity": self.severity,
            "sensor_readings": self.sensor_readings,
            "recommended_action": self.recommended_action,
            "status": (self.status or "NEW").upper(),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }


class MaintenanceSchedule(Base):
    __tablename__ = "maintenance_schedules"

    schedule_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    asset_id = Column(String(50), ForeignKey("assets.asset_id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(100), nullable=False)
    description = Column(String(500), nullable=False)
    scheduled_date = Column(DateTime, nullable=False, index=True)
    priority = Column(String(20), default="Medium", nullable=False, index=True)  # Low, Medium, High, Critical
    assigned_technician = Column(String(100), nullable=False)
    status = Column(String(20), default="SCHEDULED", nullable=False, index=True)  # SCHEDULED, IN_PROGRESS, COMPLETED, OVERDUE
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    notes = Column(String(500), nullable=True)

    # Relationship
    asset = relationship("Asset", back_populates="schedules")

    def to_dict(self):
        return {
            "id": self.schedule_id,
            "schedule_id": self.schedule_id,
            "work_order_id": f"WO-{self.schedule_id:04d}",
            "asset_id": self.asset_id,
            "asset_name": self.asset.asset_name if self.asset else self.asset_id,
            "facility_id": self.asset.facility_id if self.asset else "FAC-001",
            "floor": self.asset.floor if self.asset else "Floor 1",
            "title": self.title,
            "description": self.description,
            "scheduled_date": self.scheduled_date.isoformat() if self.scheduled_date else None,
            "priority": self.priority,
            "assigned_technician": self.assigned_technician,
            "status": (self.status or "SCHEDULED").upper(),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "notes": self.notes,
        }


class MaintenancePrediction(Base):
    __tablename__ = "maintenance_predictions"

    prediction_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    asset_id = Column(String(50), ForeignKey("assets.asset_id", ondelete="CASCADE"), nullable=False, index=True)
    predicted_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False, index=True)
    health_score = Column(Float, nullable=False)
    failure_risk_pct = Column(Float, nullable=False)
    risk_level = Column(String(20), nullable=False)  # Low, Medium, High, Critical
    estimated_days_to_failure = Column(Integer, nullable=False)
    recommendation = Column(String(255), nullable=False)
    reason = Column(String(500), nullable=False)
    anomalous_features = Column(String(500), nullable=True)

    # Relationship
    asset = relationship("Asset", back_populates="predictions")

    def to_dict(self):
        return {
            "prediction_id": self.prediction_id,
            "id": self.prediction_id,
            "asset_id": self.asset_id,
            "asset_name": self.asset.asset_name if self.asset else self.asset_id,
            "asset_type": self.asset.asset_type if self.asset else "Equipment",
            "facility_id": self.asset.facility_id if self.asset else "FAC-001",
            "floor": self.asset.floor if self.asset else "Floor 1",
            "predicted_at": self.predicted_at.isoformat() if self.predicted_at else None,
            "health_score": round(self.health_score, 1),
            "failure_risk_pct": round(self.failure_risk_pct, 1),
            "risk_level": self.risk_level,
            "estimated_days_to_failure": self.estimated_days_to_failure,
            "recommendation": self.recommendation,
            "reason": self.reason,
            "anomalous_features": self.anomalous_features,
        }


# ============================================================================
# MILESTONE 3: OCCUPANCY & SECURITY INTELLIGENCE MODELS
# ============================================================================

class Room(Base):
    __tablename__ = "rooms"

    room_id = Column(String(50), primary_key=True, index=True)
    facility_id = Column(String(50), ForeignKey("facilities.facility_id", ondelete="CASCADE"), nullable=False, index=True)
    room_name = Column(String(100), nullable=False)
    floor = Column(String(20), nullable=False, index=True)
    zone = Column(String(50), nullable=False, index=True)  # Lobby, Workspace, Conference, R&D Lab, Server Room, Cafeteria
    room_capacity = Column(Integer, nullable=False)
    current_occupancy = Column(Integer, default=0, nullable=False)
    visitor_occupancy = Column(Integer, default=0, nullable=False)
    is_restricted = Column(Integer, default=0, nullable=False)  # 1 = restricted, 0 = general
    status = Column(String(30), default="NORMAL", nullable=False, index=True)  # NORMAL, HIGH_UTILIZATION, OVERCROWDED, UNDERUTILIZED
    last_updated = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    # Relationships
    facility = relationship("Facility", back_populates="rooms")
    occupancy_records = relationship("OccupancyRecord", back_populates="room", cascade="all, delete-orphan")
    occupancy_alerts = relationship("OccupancyAlert", back_populates="room", cascade="all, delete-orphan")

    def to_dict(self):
        util_pct = (self.current_occupancy / self.room_capacity * 100.0) if self.room_capacity > 0 else 0.0
        return {
            "room_id": self.room_id,
            "facility_id": self.facility_id,
            "room_name": self.room_name,
            "floor": self.floor,
            "zone": self.zone,
            "room_capacity": self.room_capacity,
            "current_occupancy": self.current_occupancy,
            "visitor_occupancy": self.visitor_occupancy,
            "utilization_pct": round(util_pct, 1),
            "is_restricted": bool(self.is_restricted),
            "is_overcrowded": self.current_occupancy > self.room_capacity,
            "status": self.status,
            "last_updated": self.last_updated.isoformat() if self.last_updated else None,
        }


class OccupancyRecord(Base):
    __tablename__ = "occupancy_records"

    occupancy_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    facility_id = Column(String(50), ForeignKey("facilities.facility_id", ondelete="CASCADE"), nullable=False, index=True)
    room_id = Column(String(50), ForeignKey("rooms.room_id", ondelete="CASCADE"), nullable=True, index=True)
    zone = Column(String(50), nullable=False, index=True)
    occupancy_count = Column(Integer, nullable=False)
    visitor_count = Column(Integer, default=0, nullable=False)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, nullable=False, index=True)

    # Relationships
    facility = relationship("Facility", back_populates="occupancy_records")
    room = relationship("Room", back_populates="occupancy_records")

    __table_args__ = (
        Index("idx_occ_fac_ts", "facility_id", "timestamp"),
        Index("idx_occ_room_ts", "room_id", "timestamp"),
    )

    def to_dict(self):
        return {
            "occupancy_id": self.occupancy_id,
            "facility_id": self.facility_id,
            "room_id": self.room_id,
            "zone": self.zone,
            "occupancy_count": self.occupancy_count,
            "visitor_count": self.visitor_count,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


class OccupancyAlert(Base):
    __tablename__ = "occupancy_alerts"

    alert_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    facility_id = Column(String(50), ForeignKey("facilities.facility_id", ondelete="CASCADE"), nullable=False, index=True)
    room_id = Column(String(50), ForeignKey("rooms.room_id", ondelete="CASCADE"), nullable=True, index=True)
    zone = Column(String(50), nullable=False, index=True)
    alert_type = Column(String(40), nullable=False, index=True)  # OVERCROWDING, UNUSUAL_PATTERN, UNDERUTILIZATION
    severity = Column(String(20), nullable=False, index=True)  # Low, Medium, High, Critical
    title = Column(String(120), nullable=False)
    description = Column(String(500), nullable=False)
    current_occupancy = Column(Integer, default=0, nullable=False)
    capacity = Column(Integer, default=0, nullable=False)
    recommended_action = Column(String(255), nullable=False)
    status = Column(String(20), default="NEW", nullable=False, index=True)  # NEW, ACKNOWLEDGED, RESOLVED
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False, index=True)
    resolved_at = Column(DateTime, nullable=True)

    # Relationships
    facility = relationship("Facility", back_populates="occupancy_alerts")
    room = relationship("Room", back_populates="occupancy_alerts")

    def to_dict(self):
        return {
            "alert_id": self.alert_id,
            "id": self.alert_id,
            "category": "Occupancy",
            "facility_id": self.facility_id,
            "room_id": self.room_id,
            "room_name": self.room.room_name if self.room else self.zone,
            "zone": self.zone,
            "alert_type": self.alert_type,
            "severity": self.severity,
            "title": self.title,
            "description": self.description,
            "current_occupancy": self.current_occupancy,
            "capacity": self.capacity,
            "recommended_action": self.recommended_action,
            "status": (self.status or "NEW").upper(),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }


class AuthorizedUser(Base):
    __tablename__ = "authorized_users"

    user_id = Column(String(50), primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    role = Column(String(50), nullable=False, index=True)  # Employee, Security Officer, Facility Manager, Lab Researcher, Visitor, Contractor
    department = Column(String(50), nullable=False)
    badge_id = Column(String(50), unique=True, nullable=False)
    authorized_zones = Column(String(500), nullable=False)  # JSON list of zone names
    authorized_facilities = Column(String(200), nullable=False)  # JSON list of facility_ids
    status = Column(String(20), default="ACTIVE", nullable=False, index=True)  # ACTIVE, SUSPENDED, EXPIRED

    def to_dict(self):
        import json
        try:
            zones = json.loads(self.authorized_zones) if self.authorized_zones else []
        except Exception:
            zones = [z.strip() for z in (self.authorized_zones or "").split(",") if z.strip()]
        try:
            facs = json.loads(self.authorized_facilities) if self.authorized_facilities else []
        except Exception:
            facs = [f.strip() for f in (self.authorized_facilities or "").split(",") if f.strip()]
        return {
            "user_id": self.user_id,
            "name": self.name,
            "role": self.role,
            "department": self.department,
            "badge_id": self.badge_id,
            "authorized_zones": zones,
            "authorized_facilities": facs,
            "status": self.status,
        }


class AccessLog(Base):
    __tablename__ = "access_logs"

    access_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    facility_id = Column(String(50), ForeignKey("facilities.facility_id", ondelete="CASCADE"), nullable=False, index=True)
    location = Column(String(120), nullable=False)
    zone = Column(String(50), nullable=False, index=True)
    access_type = Column(String(30), nullable=False)  # ENTRY, EXIT, BADGE_SCAN
    access_status = Column(String(20), nullable=False, index=True)  # ALLOWED, DENIED
    denial_reason = Column(String(255), nullable=True)
    is_simulated = Column(Integer, default=1, nullable=False)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, nullable=False, index=True)

    # Relationships
    facility = relationship("Facility", back_populates="access_logs")
    security_events = relationship("SecurityEvent", back_populates="access_log")

    def to_dict(self):
        return {
            "access_id": self.access_id,
            "user_id": self.user_id,
            "facility_id": self.facility_id,
            "location": self.location,
            "zone": self.zone,
            "access_type": self.access_type,
            "access_status": self.access_status,
            "denial_reason": self.denial_reason,
            "is_simulated": bool(self.is_simulated),
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


class SecurityEvent(Base):
    __tablename__ = "security_events"

    event_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    facility_id = Column(String(50), ForeignKey("facilities.facility_id", ondelete="CASCADE"), nullable=False, index=True)
    access_id = Column(Integer, ForeignKey("access_logs.access_id", ondelete="SET NULL"), nullable=True, index=True)
    user_id = Column(String(50), nullable=True, index=True)
    location = Column(String(120), nullable=False)
    event_type = Column(String(60), nullable=False, index=True)  # UNAUTHORIZED_ACCESS, REPEATED_FAILED_ATTEMPTS, RESTRICTED_AREA_VIOLATION, SUSPICIOUS_OFF_HOURS
    severity = Column(String(20), nullable=False, index=True)  # Low, Medium, High, Critical
    description = Column(String(500), nullable=False)
    recommended_action = Column(String(255), nullable=False)
    status = Column(String(20), default="NEW", nullable=False, index=True)  # NEW, ACKNOWLEDGED, INVESTIGATING, RESOLVED
    investigation_notes = Column(String(500), nullable=True)
    is_simulated = Column(Integer, default=1, nullable=False)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, nullable=False, index=True)
    resolved_at = Column(DateTime, nullable=True)

    # Relationships
    facility = relationship("Facility", back_populates="security_events")
    access_log = relationship("AccessLog", back_populates="security_events")

    def to_dict(self):
        return {
            "event_id": self.event_id,
            "id": self.event_id,
            "category": "Security",
            "facility_id": self.facility_id,
            "access_id": self.access_id,
            "user_id": self.user_id,
            "location": self.location,
            "event_type": self.event_type,
            "severity": self.severity,
            "description": self.description,
            "recommended_action": self.recommended_action,
            "status": (self.status or "NEW").upper(),
            "investigation_notes": self.investigation_notes,
            "is_simulated": bool(self.is_simulated),
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "created_at": self.timestamp.isoformat() if self.timestamp else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }


# ============================================================================
# MILESTONE 4: COST OPTIMIZATION, ORCHESTRATION & ENTERPRISE REPORTING MODELS
# ============================================================================

class CostRecord(Base):
    __tablename__ = "cost_records"

    cost_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    facility_id = Column(String(50), ForeignKey("facilities.facility_id", ondelete="CASCADE"), nullable=False, index=True)
    period_month = Column(String(20), nullable=False, index=True)  # YYYY-MM
    category = Column(String(50), nullable=False, index=True)  # Energy, Water, Maintenance, Operations
    estimated_cost = Column(Float, nullable=False)
    baseline_cost = Column(Float, nullable=False)
    currency = Column(String(10), default="USD", nullable=False)
    is_simulated = Column(Integer, default=1, nullable=False)
    notes = Column(String(255), nullable=True)
    recorded_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False, index=True)

    facility = relationship("Facility", back_populates="cost_records")

    __table_args__ = (
        Index("idx_cost_fac_period", "facility_id", "period_month"),
    )

    def to_dict(self):
        return {
            "cost_id": self.cost_id,
            "facility_id": self.facility_id,
            "period_month": self.period_month,
            "category": self.category,
            "estimated_cost": round(self.estimated_cost, 2),
            "baseline_cost": round(self.baseline_cost, 2),
            "currency": self.currency,
            "is_simulated": bool(self.is_simulated),
            "notes": self.notes,
            "recorded_at": self.recorded_at.isoformat() if self.recorded_at else None,
        }


class CostOptimizationRecommendation(Base):
    __tablename__ = "cost_optimization_recommendations"

    recommendation_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    facility_id = Column(String(50), ForeignKey("facilities.facility_id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String(50), nullable=False, index=True)  # Energy, Maintenance, Occupancy, Operations
    title = Column(String(150), nullable=False)
    description = Column(String(500), nullable=False)
    supporting_evidence = Column(String(500), nullable=False)
    estimated_monthly_savings = Column(Float, default=0.0, nullable=False)
    estimated_annual_savings = Column(Float, default=0.0, nullable=False)
    actual_monthly_savings = Column(Float, nullable=True)  # Only populated when measured
    implementation_cost = Column(Float, nullable=True)
    roi_pct = Column(Float, nullable=True)
    payback_months = Column(Float, nullable=True)
    priority = Column(String(20), default="Medium", nullable=False, index=True)  # Low, Medium, High, Critical
    confidence_level = Column(String(20), default="Medium", nullable=False)  # Low, Medium, High
    confidence_score = Column(Float, default=0.75, nullable=False)
    required_actions = Column(String(500), nullable=False)
    status = Column(String(20), default="NEW", nullable=False, index=True)  # NEW, APPROVED, IN_PROGRESS, COMPLETED, REJECTED
    responsible_person = Column(String(100), nullable=True)
    dedup_key = Column(String(120), nullable=False, index=True)
    is_simulated = Column(Integer, default=1, nullable=False)
    approved_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow, nullable=False)

    facility = relationship("Facility", back_populates="cost_recommendations")
    actions = relationship("RecommendationAction", back_populates="recommendation", cascade="all, delete-orphan", order_by="desc(RecommendationAction.created_at)")

    def to_dict(self):
        return {
            "recommendation_id": self.recommendation_id,
            "id": self.recommendation_id,
            "facility_id": self.facility_id,
            "category": self.category,
            "title": self.title,
            "description": self.description,
            "supporting_evidence": self.supporting_evidence,
            "estimated_monthly_savings": round(self.estimated_monthly_savings, 2),
            "estimated_annual_savings": round(self.estimated_annual_savings, 2),
            "actual_monthly_savings": round(self.actual_monthly_savings, 2) if self.actual_monthly_savings is not None else None,
            "implementation_cost": round(self.implementation_cost, 2) if self.implementation_cost is not None else None,
            "roi_pct": round(self.roi_pct, 2) if self.roi_pct is not None else None,
            "payback_months": round(self.payback_months, 1) if self.payback_months is not None else None,
            "priority": self.priority,
            "confidence_level": self.confidence_level,
            "confidence_score": round(self.confidence_score, 2),
            "required_actions": self.required_actions,
            "status": (self.status or "NEW").upper(),
            "responsible_person": self.responsible_person,
            "dedup_key": self.dedup_key,
            "is_simulated": bool(self.is_simulated),
            "approved_at": self.approved_at.isoformat() if self.approved_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class RecommendationAction(Base):
    __tablename__ = "recommendation_actions"

    action_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    recommendation_id = Column(Integer, ForeignKey("cost_optimization_recommendations.recommendation_id", ondelete="CASCADE"), nullable=False, index=True)
    action_type = Column(String(40), nullable=False)  # CREATED, APPROVED, REJECTED, IN_PROGRESS, COMPLETED, PRIORITY_CHANGED, ACTUAL_SAVINGS_RECORDED
    previous_status = Column(String(20), nullable=True)
    new_status = Column(String(20), nullable=True)
    actor = Column(String(100), default="Facility Manager", nullable=False)
    notes = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False, index=True)

    recommendation = relationship("CostOptimizationRecommendation", back_populates="actions")

    def to_dict(self):
        return {
            "action_id": self.action_id,
            "recommendation_id": self.recommendation_id,
            "action_type": self.action_type,
            "previous_status": self.previous_status,
            "new_status": self.new_status,
            "actor": self.actor,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class FacilityHealthScore(Base):
    __tablename__ = "facility_health_scores"

    score_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    facility_id = Column(String(50), ForeignKey("facilities.facility_id", ondelete="CASCADE"), nullable=False, index=True)
    overall_score = Column(Float, nullable=False)
    energy_score = Column(Float, nullable=False)
    equipment_score = Column(Float, nullable=False)
    occupancy_score = Column(Float, nullable=False)
    security_score = Column(Float, nullable=False)
    weights_json = Column(String(300), nullable=False)
    contributing_factors_json = Column(Text, nullable=False)
    missing_data_flags_json = Column(String(300), nullable=False)
    recorded_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False, index=True)

    facility = relationship("Facility", back_populates="health_scores")

    def to_dict(self):
        import json
        return {
            "score_id": self.score_id,
            "facility_id": self.facility_id,
            "overall_score": round(self.overall_score, 1),
            "energy_score": round(self.energy_score, 1),
            "equipment_score": round(self.equipment_score, 1),
            "occupancy_score": round(self.occupancy_score, 1),
            "security_score": round(self.security_score, 1),
            "weights": json.loads(self.weights_json) if self.weights_json else {},
            "contributing_factors": json.loads(self.contributing_factors_json) if self.contributing_factors_json else [],
            "missing_data_flags": json.loads(self.missing_data_flags_json) if self.missing_data_flags_json else [],
            "recorded_at": self.recorded_at.isoformat() if self.recorded_at else None,
        }


class OrchestrationRun(Base):
    __tablename__ = "orchestration_runs"

    run_id = Column(String(50), primary_key=True, index=True)
    facility_id = Column(String(50), nullable=False, index=True)
    trigger_mode = Column(String(30), default="ALL_AGENTS", nullable=False)
    selected_agents_json = Column(String(300), nullable=False)
    status = Column(String(30), default="RUNNING", nullable=False, index=True)  # RUNNING, COMPLETED, PARTIAL_SUCCESS, FAILED
    total_duration_ms = Column(Float, default=0.0, nullable=False)
    cross_domain_patterns_json = Column(Text, nullable=True)
    consolidated_summary = Column(String(1000), nullable=True)
    started_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False, index=True)
    completed_at = Column(DateTime, nullable=True)

    agent_results = relationship("OrchestrationAgentResult", back_populates="orchestration_run", cascade="all, delete-orphan")

    def to_dict(self):
        import json
        return {
            "run_id": self.run_id,
            "facility_id": self.facility_id,
            "trigger_mode": self.trigger_mode,
            "selected_agents": json.loads(self.selected_agents_json) if self.selected_agents_json else [],
            "status": self.status,
            "total_duration_ms": round(self.total_duration_ms, 2),
            "cross_domain_patterns": json.loads(self.cross_domain_patterns_json) if self.cross_domain_patterns_json else [],
            "consolidated_summary": self.consolidated_summary,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "agent_results": [r.to_dict() for r in self.agent_results] if self.agent_results else [],
        }


class OrchestrationAgentResult(Base):
    __tablename__ = "orchestration_agent_results"

    result_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    run_id = Column(String(50), ForeignKey("orchestration_runs.run_id", ondelete="CASCADE"), nullable=False, index=True)
    agent_name = Column(String(50), nullable=False, index=True)
    status = Column(String(20), nullable=False)  # SUCCESS, FAILED, SKIPPED
    duration_ms = Column(Float, default=0.0, nullable=False)
    summary = Column(String(500), nullable=True)
    metrics_json = Column(Text, nullable=True)
    error_message = Column(String(500), nullable=True)
    executed_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    orchestration_run = relationship("OrchestrationRun", back_populates="agent_results")

    def to_dict(self):
        import json
        return {
            "result_id": self.result_id,
            "run_id": self.run_id,
            "agent_name": self.agent_name,
            "status": self.status,
            "duration_ms": round(self.duration_ms, 2),
            "summary": self.summary,
            "metrics": json.loads(self.metrics_json) if self.metrics_json else {},
            "error_message": self.error_message,
            "executed_at": self.executed_at.isoformat() if self.executed_at else None,
        }


class FacilityReport(Base):
    __tablename__ = "facility_reports"

    report_id = Column(String(50), primary_key=True, index=True)
    facility_id = Column(String(50), nullable=False, index=True)
    report_category = Column(String(60), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    start_date = Column(String(30), nullable=False)
    end_date = Column(String(30), nullable=False)
    summary = Column(String(1000), nullable=False)
    report_payload_json = Column(Text, nullable=False)
    is_simulated = Column(Integer, default=1, nullable=False)
    generated_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False, index=True)

    def to_dict(self, include_payload: bool = True):
        import json
        res = {
            "report_id": self.report_id,
            "facility_id": self.facility_id,
            "report_category": self.report_category,
            "title": self.title,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "summary": self.summary,
            "is_simulated": bool(self.is_simulated),
            "generated_at": self.generated_at.isoformat() if self.generated_at else None,
        }
        if include_payload:
            res["payload"] = json.loads(self.report_payload_json) if self.report_payload_json else {}
        return res
