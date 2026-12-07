import datetime
import math
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.config import settings
from app.database.models import (
    Facility,
    EnergyMeter,
    EnergyUsage,
    EnergyAlert,
    Asset,
    MaintenanceAlert,
    MaintenanceSchedule,
    Room,
    OccupancyAlert,
    SecurityEvent,
    AccessLog,
    CostRecord,
    CostOptimizationRecommendation,
    RecommendationAction,
)


class CostOptimizationEngine:
    """
    Financial & Cross-Domain Cost Optimization Engine (Milestone 4).
    Uses transparent formulas with safe zero/missing-value handling and
    strict separation between estimated and measured (actual) savings.
    """

    # Configurable operational cost assumptions (explicitly labeled as simulated)
    PREVENTIVE_WO_COST_USD = 320.0
    CORRECTIVE_CRITICAL_COST_USD = 1450.0
    DEGRADED_ASSET_RISK_COST_USD = 680.0
    UNDERUTILIZED_ROOM_HVAC_WASTE_USD = 95.0

    @staticmethod
    def calculate_financial_metrics(
        estimated_monthly_savings: float,
        implementation_cost: Optional[float]
    ) -> Tuple[float, Optional[float], Optional[float]]:
        """
        Transparent financial formulas:
        - Annual Savings = Monthly Savings * 12
        - ROI (%) = ((Annual Savings - Implementation Cost) / Implementation Cost) * 100
        - Payback Period (months) = Implementation Cost / Monthly Savings
        Handles zero or missing inputs safely without division errors.
        """
        monthly = max(0.0, float(estimated_monthly_savings or 0.0))
        annual = round(monthly * 12.0, 2)

        if implementation_cost is None or float(implementation_cost) <= 0:
            return annual, None, None

        impl = float(implementation_cost)
        roi_pct = round(((annual - impl) / impl) * 100.0, 2)
        payback_months = round(impl / monthly, 1) if monthly > 0 else None
        return annual, roi_pct, payback_months

    def ensure_cost_records_seeded(self, db: Session) -> int:
        """Seeds 6 months of simulated historical cost records if cost_records is empty."""
        if db.query(CostRecord).count() > 0:
            return 0

        facilities = db.query(Facility).all()
        if not facilities:
            return 0

        now = datetime.datetime.utcnow()
        inserted = 0
        for fac in facilities:
            scale = 1.0 if fac.facility_id == "FAC-001" else 0.68
            for m_offset in range(5, -1, -1):
                # Approximate month start
                dt = (now.replace(day=1) - datetime.timedelta(days=m_offset * 28)).replace(day=1)
                period = dt.strftime("%Y-%m")
                seasonal = 1.0 + 0.08 * math.sin(m_offset * 1.1)

                categories = [
                    ("Energy", 4200.0 * scale * seasonal, 4500.0 * scale, "Electricity tariff @ $0.14/kWh (Simulated)"),
                    ("Water", 540.0 * scale * seasonal, 580.0 * scale, "Water tariff @ $0.004/L (Simulated)"),
                    ("Maintenance", 2850.0 * scale * (1.0 + 0.04 * (5 - m_offset)), 3100.0 * scale, "Preventive & corrective work orders (Simulated)"),
                    ("Operations", 1900.0 * scale, 2000.0 * scale, "Facility space & operations overhead (Simulated)"),
                ]
                for cat, est, base, note in categories:
                    db.add(CostRecord(
                        facility_id=fac.facility_id,
                        period_month=period,
                        category=cat,
                        estimated_cost=round(est, 2),
                        baseline_cost=round(base, 2),
                        currency="USD",
                        is_simulated=1,
                        notes=note,
                        recorded_at=dt
                    ))
                    inserted += 1
        db.commit()
        return inserted

    def analyze_facility_costs(
        self,
        db: Session,
        facility_id: str = "all",
        days: int = 30
    ) -> Dict[str, Any]:
        """Collects & validates operational cost metrics across Energy, Maintenance, Occupancy, and Security."""
        self.ensure_cost_records_seeded(db)
        cutoff = datetime.datetime.utcnow() - datetime.timedelta(days=days)

        # 1. Energy & Water Cost Analysis
        e_q = (
            db.query(
                func.coalesce(func.sum(EnergyUsage.electricity_usage), 0.0).label("elec"),
                func.coalesce(func.sum(EnergyUsage.water_usage), 0.0).label("water"),
                func.coalesce(func.sum(EnergyUsage.hvac_usage), 0.0).label("hvac"),
                func.coalesce(func.sum(EnergyUsage.lighting_usage), 0.0).label("lighting"),
            )
            .join(EnergyMeter, EnergyUsage.meter_id == EnergyMeter.meter_id)
            .filter(EnergyUsage.timestamp >= cutoff)
        )
        if facility_id and facility_id.lower() != "all":
            e_q = e_q.filter(EnergyMeter.facility_id == facility_id)
        e_row = e_q.first()

        elec_kwh = float(e_row.elec or 0.0) if e_row else 0.0
        water_l = float(e_row.water or 0.0) if e_row else 0.0
        hvac_kwh = float(e_row.hvac or 0.0) if e_row else 0.0
        lighting_kwh = float(e_row.lighting or 0.0) if e_row else 0.0

        # Normalize to 30-day monthly equivalent
        factor = 30.0 / max(1, days)
        monthly_elec_cost = round(elec_kwh * settings.ELECTRICITY_TARIFF_PER_KWH * factor, 2)
        monthly_water_cost = round(water_l * settings.WATER_TARIFF_PER_LITRE * factor, 2)
        monthly_hvac_cost = round(hvac_kwh * settings.ELECTRICITY_TARIFF_PER_KWH * factor, 2)
        monthly_lighting_cost = round(lighting_kwh * settings.ELECTRICITY_TARIFF_PER_KWH * factor, 2)

        ea_q = db.query(EnergyAlert).filter(EnergyAlert.created_at >= cutoff)
        if facility_id and facility_id.lower() != "all":
            ea_q = ea_q.filter(EnergyAlert.facility_id == facility_id)
        energy_alerts = ea_q.all()
        wastage_kwh = sum(max(0.0, a.actual_consumption - a.expected_consumption) for a in energy_alerts)
        energy_wastage_cost = round(wastage_kwh * settings.ELECTRICITY_TARIFF_PER_KWH, 2)

        # 2. Maintenance Cost Analysis
        a_q = db.query(Asset)
        if facility_id and facility_id.lower() != "all":
            a_q = a_q.filter(Asset.facility_id == facility_id)
        assets = a_q.all()

        critical_assets = [a for a in assets if a.operational_status == "CRITICAL" or a.health_score < 50]
        degraded_assets = [a for a in assets if a.operational_status in ("DEGRADED", "WARNING") or (50 <= a.health_score < 75)]

        wo_q = db.query(MaintenanceSchedule).join(Asset, MaintenanceSchedule.asset_id == Asset.asset_id)
        if facility_id and facility_id.lower() != "all":
            wo_q = wo_q.filter(Asset.facility_id == facility_id)
        open_wos = wo_q.filter(MaintenanceSchedule.status != "COMPLETED").count()

        monthly_maint_cost = round(
            (open_wos * self.PREVENTIVE_WO_COST_USD)
            + (len(critical_assets) * self.CORRECTIVE_CRITICAL_COST_USD)
            + (len(degraded_assets) * self.DEGRADED_ASSET_RISK_COST_USD * 0.5),
            2,
        )

        # 3. Occupancy Resource Analysis
        r_q = db.query(Room)
        if facility_id and facility_id.lower() != "all":
            r_q = r_q.filter(Room.facility_id == facility_id)
        rooms = r_q.all()
        underutilized_rooms = [r for r in rooms if r.room_capacity > 0 and (r.current_occupancy / r.room_capacity) < 0.25]
        overcrowded_rooms = [r for r in rooms if r.current_occupancy > r.room_capacity]
        monthly_occ_waste_cost = round(len(underutilized_rooms) * self.UNDERUTILIZED_ROOM_HVAC_WASTE_USD, 2)

        # 4. Security Operational Workload (NO invented monetary value for security incidents)
        sec_q = db.query(SecurityEvent)
        if facility_id and facility_id.lower() != "all":
            sec_q = sec_q.filter(SecurityEvent.facility_id == facility_id)
        sec_events = sec_q.all()
        active_sec_events = [e for e in sec_events if (e.status or "").upper() != "RESOLVED"]
        high_crit_sec = [e for e in active_sec_events if e.severity in ("High", "Critical")]

        total_monthly_cost = round(
            monthly_elec_cost + monthly_water_cost + monthly_maint_cost + monthly_occ_waste_cost,
            2,
        )

        return {
            "facility_id": facility_id,
            "lookback_days": days,
            "is_simulated": True,
            "currency": "USD",
            "energy": {
                "electricity_kwh": round(elec_kwh, 2),
                "water_litres": round(water_l, 2),
                "monthly_electricity_cost": monthly_elec_cost,
                "monthly_water_cost": monthly_water_cost,
                "monthly_hvac_cost": monthly_hvac_cost,
                "monthly_lighting_cost": monthly_lighting_cost,
                "anomaly_count": len(energy_alerts),
                "anomaly_wastage_cost": energy_wastage_cost,
            },
            "maintenance": {
                "total_assets": len(assets),
                "critical_assets_count": len(critical_assets),
                "degraded_assets_count": len(degraded_assets),
                "open_work_orders": open_wos,
                "estimated_monthly_maintenance_cost": monthly_maint_cost,
            },
            "occupancy": {
                "total_rooms": len(rooms),
                "underutilized_rooms_count": len(underutilized_rooms),
                "overcrowded_rooms_count": len(overcrowded_rooms),
                "estimated_underutilized_waste_cost": monthly_occ_waste_cost,
            },
            "security_workload": {
                "total_events": len(sec_events),
                "active_incidents": len(active_sec_events),
                "high_critical_incidents": len(high_crit_sec),
                "note": "Security incidents are tracked operationally without fabricated monetary valuation.",
            },
            "total_estimated_monthly_operating_cost": total_monthly_cost,
        }

    def generate_and_persist_recommendations(
        self,
        db: Session,
        facility_id: str = "all",
        days: int = 30
    ) -> Dict[str, Any]:
        """
        Generates explainable, deduplicated cost-optimization recommendations
        per facility from validated operational data and persists them in SQL.
        """
        target_facs = (
            [f.facility_id for f in db.query(Facility).all()]
            if facility_id.lower() == "all"
            else [facility_id]
        )

        created_items = []
        updated_items = []

        for fid in target_facs:
            analysis = self.analyze_facility_costs(db, fid, days=days)
            e = analysis["energy"]
            m = analysis["maintenance"]
            o = analysis["occupancy"]

            candidates = []

            # Candidate 1: HVAC Schedule & Anomaly Wastage Optimization
            if e["monthly_hvac_cost"] > 0 or e["anomaly_wastage_cost"] > 0:
                est_save = round(max(120.0, e["monthly_hvac_cost"] * 0.14 + e["anomaly_wastage_cost"] * 0.45), 2)
                candidates.append({
                    "dedup_key": f"{fid}:Energy:hvac_schedule_optimization",
                    "category": "Energy",
                    "title": f"Optimize HVAC Schedules & Eliminate Peak Drift ({fid})",
                    "description": "Adjust HVAC chiller setpoints and pre-cooling schedules during off-peak hours to reduce peak demand wastage.",
                    "supporting_evidence": f"Monthly HVAC spend ${e['monthly_hvac_cost']:.2f} with {e['anomaly_count']} detected energy anomalies (${e['anomaly_wastage_cost']:.2f} wastage).",
                    "estimated_monthly_savings": est_save,
                    "implementation_cost": 1200.0,
                    "priority": "Critical" if e["anomaly_count"] >= 3 else "High",
                    "confidence_level": "High",
                    "confidence_score": 0.89,
                    "required_actions": "Update BMS HVAC setback schedule (6 PM - 7 AM) and recalibrate zone damper sensors.",
                })

            # Candidate 2: Smart Lighting & After-Hours Dimming
            if e["monthly_lighting_cost"] > 0:
                est_save = round(max(65.0, e["monthly_lighting_cost"] * 0.18), 2)
                candidates.append({
                    "dedup_key": f"{fid}:Energy:lighting_automation",
                    "category": "Energy",
                    "title": f"Automate Occupancy-Linked Lighting Controls ({fid})",
                    "description": "Enable daylight harvesting and motion-triggered dimming across corridors and open workspaces.",
                    "supporting_evidence": f"Monthly lighting energy cost estimated at ${e['monthly_lighting_cost']:.2f} across {days}-day telemetry.",
                    "estimated_monthly_savings": est_save,
                    "implementation_cost": 650.0,
                    "priority": "Medium",
                    "confidence_level": "High",
                    "confidence_score": 0.85,
                    "required_actions": "Link floor lighting relays to occupancy sensor schedules and reduce after-hours baseline to 15%.",
                })

            # Candidate 3: Preventive Maintenance for Critical/Degraded Assets
            if m["critical_assets_count"] > 0 or m["degraded_assets_count"] > 0:
                est_save = round(
                    max(220.0, m["critical_assets_count"] * 520.0 + m["degraded_assets_count"] * 210.0),
                    2,
                )
                candidates.append({
                    "dedup_key": f"{fid}:Maintenance:preventive_over_corrective",
                    "category": "Maintenance",
                    "title": f"Shift Critical Assets to Preventive Maintenance ({fid})",
                    "description": "Prioritize scheduled preventive servicing for degraded/critical equipment to avoid costly emergency repairs and downtime.",
                    "supporting_evidence": f"{m['critical_assets_count']} critical and {m['degraded_assets_count']} degraded assets with {m['open_work_orders']} open work orders.",
                    "estimated_monthly_savings": est_save,
                    "implementation_cost": 1800.0,
                    "priority": "Critical" if m["critical_assets_count"] >= 2 else "High",
                    "confidence_level": "High",
                    "confidence_score": 0.86,
                    "required_actions": "Approve preventive work orders for top-risk chillers/AHUs before predicted failure window.",
                })

            # Candidate 4: Underutilized Workspace Consolidation & Eco-Setback
            if o["underutilized_rooms_count"] > 0:
                est_save = round(max(95.0, o["underutilized_rooms_count"] * self.UNDERUTILIZED_ROOM_HVAC_WASTE_USD * 1.25), 2)
                candidates.append({
                    "dedup_key": f"{fid}:Occupancy:underutilized_consolidation",
                    "category": "Occupancy",
                    "title": f"Consolidate Underutilized Spaces & Apply Eco-Setback ({fid})",
                    "description": "Reallocate low-occupancy rooms to flexible hot-desking zones and apply HVAC/lighting eco-setbacks.",
                    "supporting_evidence": f"{o['underutilized_rooms_count']} rooms operating below 25% capacity (${o['estimated_underutilized_waste_cost']:.2f}/mo waste).",
                    "estimated_monthly_savings": est_save,
                    "implementation_cost": 400.0,
                    "priority": "Medium",
                    "confidence_level": "Medium",
                    "confidence_score": 0.78,
                    "required_actions": "Enable zone isolation dampers and consolidate team bookings into high-efficiency floors.",
                })

            for cand in candidates:
                annual, roi, payback = self.calculate_financial_metrics(
                    cand["estimated_monthly_savings"],
                    cand["implementation_cost"],
                )
                existing = (
                    db.query(CostOptimizationRecommendation)
                    .filter(
                        CostOptimizationRecommendation.dedup_key == cand["dedup_key"],
                        CostOptimizationRecommendation.status.in_(["NEW", "APPROVED", "IN_PROGRESS"]),
                    )
                    .first()
                )
                if existing:
                    existing.supporting_evidence = cand["supporting_evidence"]
                    existing.estimated_monthly_savings = cand["estimated_monthly_savings"]
                    existing.estimated_annual_savings = annual
                    existing.roi_pct = roi
                    existing.payback_months = payback
                    existing.updated_at = datetime.datetime.utcnow()
                    updated_items.append(existing.to_dict())
                else:
                    rec = CostOptimizationRecommendation(
                        facility_id=fid,
                        category=cand["category"],
                        title=cand["title"],
                        description=cand["description"],
                        supporting_evidence=cand["supporting_evidence"],
                        estimated_monthly_savings=cand["estimated_monthly_savings"],
                        estimated_annual_savings=annual,
                        actual_monthly_savings=None,
                        implementation_cost=cand["implementation_cost"],
                        roi_pct=roi,
                        payback_months=payback,
                        priority=cand["priority"],
                        confidence_level=cand["confidence_level"],
                        confidence_score=cand["confidence_score"],
                        required_actions=cand["required_actions"],
                        status="NEW",
                        dedup_key=cand["dedup_key"],
                        is_simulated=1,
                    )
                    db.add(rec)
                    db.flush()
                    db.add(RecommendationAction(
                        recommendation_id=rec.recommendation_id,
                        action_type="CREATED",
                        previous_status=None,
                        new_status="NEW",
                        actor="CostOptimizationAgent",
                        notes="Generated from cross-domain operational analysis",
                    ))
                    created_items.append(rec.to_dict())

        db.commit()
        return {
            "created_count": len(created_items),
            "updated_count": len(updated_items),
            "created": created_items,
            "updated": updated_items,
        }

    def get_summary(
        self,
        db: Session,
        facility_id: str = "all",
        days: int = 30,
        category: str = "all",
        status: str = "all",
    ) -> Dict[str, Any]:
        """Aggregates Executive Dashboard KPIs & chart series from persisted data."""
        analysis = self.analyze_facility_costs(db, facility_id=facility_id, days=days)

        rec_q = db.query(CostOptimizationRecommendation)
        if facility_id and facility_id.lower() != "all":
            rec_q = rec_q.filter(CostOptimizationRecommendation.facility_id == facility_id)
        if category and category.lower() != "all":
            rec_q = rec_q.filter(CostOptimizationRecommendation.category.ilike(category))
        if status and status.lower() != "all":
            rec_q = rec_q.filter(CostOptimizationRecommendation.status.ilike(status))

        recs = rec_q.order_by(CostOptimizationRecommendation.estimated_annual_savings.desc()).all()
        active_recs = [r for r in recs if (r.status or "").upper() not in ("REJECTED", "COMPLETED")]

        est_monthly_savings = round(sum(r.estimated_monthly_savings for r in active_recs), 2)
        est_annual_savings = round(est_monthly_savings * 12.0, 2)
        actual_monthly_savings = round(
            sum(r.actual_monthly_savings for r in recs if r.actual_monthly_savings is not None), 2
        )

        total_op_cost = analysis["total_estimated_monthly_operating_cost"]
        reduction_pct = round((est_monthly_savings / total_op_cost) * 100.0, 1) if total_op_cost > 0 else 0.0

        # Critical alerts across all domains
        crit_maint = db.query(MaintenanceAlert).filter(MaintenanceAlert.severity == "Critical", MaintenanceAlert.status != "RESOLVED")
        crit_occ = db.query(OccupancyAlert).filter(OccupancyAlert.severity == "Critical", OccupancyAlert.status != "RESOLVED")
        crit_sec = db.query(SecurityEvent).filter(SecurityEvent.severity == "Critical", SecurityEvent.status != "RESOLVED")
        crit_energy = db.query(EnergyAlert).filter(EnergyAlert.severity == "Critical")
        if facility_id and facility_id.lower() != "all":
            crit_maint = crit_maint.filter(MaintenanceAlert.facility_id == facility_id)
            crit_occ = crit_occ.filter(OccupancyAlert.facility_id == facility_id)
            crit_sec = crit_sec.filter(SecurityEvent.facility_id == facility_id)
            crit_energy = crit_energy.filter(EnergyAlert.facility_id == facility_id)

        critical_alerts_count = (
            crit_maint.count() + crit_occ.count() + crit_sec.count() + crit_energy.count()
        )

        # Cost Distribution chart data
        cost_distribution = [
            {"category": "Electricity", "cost": analysis["energy"]["monthly_electricity_cost"]},
            {"category": "Water", "cost": analysis["energy"]["monthly_water_cost"]},
            {"category": "Maintenance", "cost": analysis["maintenance"]["estimated_monthly_maintenance_cost"]},
            {"category": "Space Waste", "cost": analysis["occupancy"]["estimated_underutilized_waste_cost"]},
        ]

        # Monthly Cost Trend & Energy vs Maintenance Cost from cost_records
        cr_q = db.query(CostRecord)
        if facility_id and facility_id.lower() != "all":
            cr_q = cr_q.filter(CostRecord.facility_id == facility_id)
        cost_rows = cr_q.order_by(CostRecord.period_month.asc()).all()

        trend_map: Dict[str, Dict[str, float]] = {}
        for row in cost_rows:
            pm = row.period_month
            if pm not in trend_map:
                trend_map[pm] = {"period": pm, "total_cost": 0.0, "baseline_cost": 0.0, "energy_cost": 0.0, "maintenance_cost": 0.0}
            trend_map[pm]["total_cost"] = round(trend_map[pm]["total_cost"] + row.estimated_cost, 2)
            trend_map[pm]["baseline_cost"] = round(trend_map[pm]["baseline_cost"] + row.baseline_cost, 2)
            if row.category in ("Energy", "Water"):
                trend_map[pm]["energy_cost"] = round(trend_map[pm]["energy_cost"] + row.estimated_cost, 2)
            elif row.category == "Maintenance":
                trend_map[pm]["maintenance_cost"] = round(trend_map[pm]["maintenance_cost"] + row.estimated_cost, 2)

        monthly_cost_trend = list(trend_map.values())

        # Savings Opportunity by Category
        sav_cat_map: Dict[str, float] = {}
        prio_map: Dict[str, int] = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
        for r in active_recs:
            sav_cat_map[r.category] = round(sav_cat_map.get(r.category, 0.0) + r.estimated_annual_savings, 2)
            if r.priority in prio_map:
                prio_map[r.priority] += 1

        savings_by_category = [{"category": k, "annual_savings": v} for k, v in sav_cat_map.items()]
        priority_distribution = [{"priority": k, "count": v} for k, v in prio_map.items() if v > 0]

        return {
            "facility_id": facility_id,
            "currency": "USD",
            "is_simulated": True,
            "kpis": {
                "total_estimated_operating_cost": total_op_cost,
                "estimated_monthly_savings": est_monthly_savings,
                "estimated_annual_savings": est_annual_savings,
                "actual_monthly_savings": actual_monthly_savings,
                "cost_reduction_opportunity_pct": reduction_pct,
                "active_recommendations_count": len(active_recs),
                "total_recommendations_count": len(recs),
                "critical_alerts_count": critical_alerts_count,
            },
            "charts": {
                "operational_cost_distribution": cost_distribution,
                "monthly_cost_trend": monthly_cost_trend,
                "savings_by_category": savings_by_category,
                "priority_distribution": priority_distribution,
            },
            "analysis": analysis,
        }


cost_optimization_engine = CostOptimizationEngine()
