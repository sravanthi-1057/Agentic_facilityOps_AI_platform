import json
import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from app.database.models import (
    Facility,
    EnergyMeter,
    EnergyUsage,
    EnergyAlert,
    Asset,
    MaintenanceAlert,
    Room,
    AccessLog,
    SecurityEvent,
    FacilityHealthScore,
)


DEFAULT_HEALTH_WEIGHTS = {
    "energy": 0.30,
    "equipment": 0.30,
    "occupancy": 0.20,
    "security": 0.20,
}


class FacilityIntelligenceEngine:
    """
    Computes consolidated, explainable 0-100 Facility Health Scores
    across Energy, Equipment, Occupancy, and Security domains.
    Missing data is flagged and scored conservatively (50.0), never as 100.0.
    """

    def _normalize_weights(self, weights: Optional[Dict[str, float]]) -> Dict[str, float]:
        w = dict(DEFAULT_HEALTH_WEIGHTS)
        if weights:
            for k in w:
                if k in weights and weights[k] is not None:
                    w[k] = max(0.0, float(weights[k]))
        total = sum(w.values())
        if total <= 0:
            return dict(DEFAULT_HEALTH_WEIGHTS)
        return {k: round(v / total, 4) for k, v in w.items()}

    def compute_facility_health(
        self,
        db: Session,
        facility_id: str,
        weights: Optional[Dict[str, float]] = None,
        persist: bool = True,
    ) -> Dict[str, Any]:
        norm_weights = self._normalize_weights(weights)
        missing_flags: List[str] = []
        factors: List[Dict[str, Any]] = []

        # 1. Energy Efficiency Score
        usage_count = (
            db.query(EnergyUsage)
            .join(EnergyMeter, EnergyUsage.meter_id == EnergyMeter.meter_id)
            .filter(EnergyMeter.facility_id == facility_id)
            .count()
        )
        if usage_count == 0:
            energy_score = 50.0
            missing_flags.append("energy_data_missing")
            factors.append({"domain": "Energy", "impact": "Neutral (50.0)", "detail": "No energy meter telemetry found; cannot assume optimal efficiency."})
        else:
            alerts = db.query(EnergyAlert).filter(EnergyAlert.facility_id == facility_id).all()
            sev_pen = {"Critical": 14.0, "High": 8.0, "Medium": 4.0, "Low": 2.0}
            penalty = min(65.0, sum(sev_pen.get(a.severity, 3.0) for a in alerts))
            energy_score = round(max(10.0, 95.0 - penalty), 1)
            factors.append({
                "domain": "Energy",
                "impact": f"-{penalty:.1f} pts" if penalty > 0 else "Optimal",
                "detail": f"{len(alerts)} energy anomaly alerts recorded across {usage_count} readings."
            })

        # 2. Equipment Health Score
        assets = db.query(Asset).filter(Asset.facility_id == facility_id).all()
        if not assets:
            equipment_score = 50.0
            missing_flags.append("equipment_data_missing")
            factors.append({"domain": "Equipment", "impact": "Neutral (50.0)", "detail": "No monitored assets registered for this facility."})
        else:
            avg_health = sum(a.health_score for a in assets) / len(assets)
            crit_alerts = (
                db.query(MaintenanceAlert)
                .filter(
                    MaintenanceAlert.facility_id == facility_id,
                    MaintenanceAlert.severity == "Critical",
                    MaintenanceAlert.status != "RESOLVED",
                )
                .count()
            )
            equipment_score = round(max(10.0, min(100.0, avg_health - min(15.0, crit_alerts * 3.0))), 1)
            factors.append({
                "domain": "Equipment",
                "impact": f"Avg health {avg_health:.1f}%",
                "detail": f"{len(assets)} monitored assets; {crit_alerts} active critical maintenance alerts."
            })

        # 3. Occupancy Efficiency Score
        rooms = db.query(Room).filter(Room.facility_id == facility_id).all()
        if not rooms:
            occupancy_score = 50.0
            missing_flags.append("occupancy_data_missing")
            factors.append({"domain": "Occupancy", "impact": "Neutral (50.0)", "detail": "No room occupancy telemetry found."})
        else:
            overcrowded = sum(1 for r in rooms if r.current_occupancy > r.room_capacity)
            underutilized = sum(1 for r in rooms if r.room_capacity > 0 and (r.current_occupancy / r.room_capacity) < 0.25)
            occ_penalty = min(55.0, overcrowded * 7.0 + underutilized * 3.5)
            occupancy_score = round(max(10.0, 92.0 - occ_penalty), 1)
            factors.append({
                "domain": "Occupancy",
                "impact": f"-{occ_penalty:.1f} pts" if occ_penalty > 0 else "Balanced",
                "detail": f"{overcrowded} overcrowded and {underutilized} underutilized rooms out of {len(rooms)}."
            })

        # 4. Security Performance Score
        logs_count = db.query(AccessLog).filter(AccessLog.facility_id == facility_id).count()
        if logs_count == 0:
            security_score = 50.0
            missing_flags.append("security_data_missing")
            factors.append({"domain": "Security", "impact": "Neutral (50.0)", "detail": "No access control logs found; unverified security posture."})
        else:
            active_sec = (
                db.query(SecurityEvent)
                .filter(SecurityEvent.facility_id == facility_id, SecurityEvent.status != "RESOLVED")
                .all()
            )
            sec_pen_map = {"Critical": 12.0, "High": 7.0, "Medium": 4.0, "Low": 2.0}
            sec_pen = min(65.0, sum(sec_pen_map.get(e.severity, 3.0) for e in active_sec))
            security_score = round(max(10.0, 96.0 - sec_pen), 1)
            factors.append({
                "domain": "Security",
                "impact": f"-{sec_pen:.1f} pts" if sec_pen > 0 else "Strong",
                "detail": f"{len(active_sec)} unresolved security incidents across {logs_count} access events."
            })

        overall = round(
            energy_score * norm_weights["energy"]
            + equipment_score * norm_weights["equipment"]
            + occupancy_score * norm_weights["occupancy"]
            + security_score * norm_weights["security"],
            1,
        )

        if persist:
            snap = FacilityHealthScore(
                facility_id=facility_id,
                overall_score=overall,
                energy_score=energy_score,
                equipment_score=equipment_score,
                occupancy_score=occupancy_score,
                security_score=security_score,
                weights_json=json.dumps(norm_weights),
                contributing_factors_json=json.dumps(factors),
                missing_data_flags_json=json.dumps(missing_flags),
                recorded_at=datetime.datetime.utcnow(),
            )
            db.add(snap)
            db.commit()

        return {
            "facility_id": facility_id,
            "overall_score": overall,
            "domain_scores": {
                "energy_score": energy_score,
                "equipment_score": equipment_score,
                "occupancy_score": occupancy_score,
                "security_score": security_score,
            },
            "weights": norm_weights,
            "contributing_factors": factors,
            "missing_data_flags": missing_flags,
            "has_missing_data": len(missing_flags) > 0,
            "recorded_at": datetime.datetime.utcnow().isoformat(),
        }

    def get_all_facility_health(
        self,
        db: Session,
        weights: Optional[Dict[str, float]] = None,
        persist: bool = False,
    ) -> Dict[str, Any]:
        facilities = db.query(Facility).order_by(Facility.facility_id.asc()).all()
        per_facility = []
        for fac in facilities:
            score_data = self.compute_facility_health(db, fac.facility_id, weights=weights, persist=persist)
            score_data["facility_name"] = fac.facility_name
            per_facility.append(score_data)

        avg_overall = round(
            sum(f["overall_score"] for f in per_facility) / len(per_facility), 1
        ) if per_facility else 0.0

        # Historical trend from persisted snapshots
        hist_rows = (
            db.query(FacilityHealthScore)
            .order_by(FacilityHealthScore.recorded_at.desc())
            .limit(40)
            .all()
        )
        history = [h.to_dict() for h in reversed(hist_rows)]

        return {
            "overall_portfolio_score": avg_overall,
            "weights_formula": "Overall = (Energy * w_e) + (Equipment * w_eq) + (Occupancy * w_o) + (Security * w_s)",
            "facilities": per_facility,
            "history": history,
        }


facility_intelligence_engine = FacilityIntelligenceEngine()
