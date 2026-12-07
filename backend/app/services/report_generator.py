import io
import csv
import json
import uuid
import datetime
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from fpdf import FPDF

from app.database.models import (
    Facility,
    Asset,
    Room,
    SecurityEvent,
    CostOptimizationRecommendation,
    FacilityReport,
)
from app.services.cost_optimization_engine import cost_optimization_engine
from app.services.facility_intelligence_engine import facility_intelligence_engine
from app.services.occupancy_engine import occupancy_engine


class ReportGenerator:
    """
    Generates persisted Facility Intelligence Reports and exports
    structured CSV and multi-section PDF documents from real database state.
    """

    def generate_report(
        self,
        db: Session,
        facility_id: str = "all",
        report_category: str = "executive_summary",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = datetime.datetime.utcnow()
        end_dt_str = end_date or now.strftime("%Y-%m-%d")
        start_dt_str = start_date or (now - datetime.timedelta(days=30)).strftime("%Y-%m-%d")

        try:
            d_start = datetime.datetime.strptime(start_dt_str, "%Y-%m-%d")
            d_end = datetime.datetime.strptime(end_dt_str, "%Y-%m-%d")
            days = max(1, min(365, (d_end - d_start).days or 30))
        except Exception:
            days = 30

        cost_summary = cost_optimization_engine.get_summary(db, facility_id=facility_id, days=days)
        health_data = facility_intelligence_engine.get_all_facility_health(db, persist=False)
        occ_stats = occupancy_engine.get_current_stats(db, facility_id=facility_id)

        rec_q = db.query(CostOptimizationRecommendation)
        if facility_id and facility_id.lower() != "all":
            rec_q = rec_q.filter(CostOptimizationRecommendation.facility_id == facility_id)
        recs = [r.to_dict() for r in rec_q.order_by(CostOptimizationRecommendation.estimated_annual_savings.desc()).limit(15).all()]

        asset_q = db.query(Asset)
        sec_q = db.query(SecurityEvent)
        if facility_id and facility_id.lower() != "all":
            asset_q = asset_q.filter(Asset.facility_id == facility_id)
            sec_q = sec_q.filter(SecurityEvent.facility_id == facility_id)

        assets_count = asset_q.count()
        critical_assets = asset_q.filter(Asset.operational_status == "CRITICAL").count()
        sec_events_count = sec_q.count()
        sec_unresolved = sec_q.filter(SecurityEvent.status != "RESOLVED").count()

        facilities = db.query(Facility).all()
        fac_info = [f.to_dict() for f in facilities if facility_id.lower() == "all" or f.facility_id == facility_id]

        kpis = cost_summary["kpis"]
        title_map = {
            "executive_summary": "Executive Facility Operations & Intelligence Summary",
            "energy": "Energy Consumption & Tariff Cost Report",
            "maintenance": "Predictive Maintenance & Asset Health Report",
            "occupancy": "Space Utilization & Occupancy Intelligence Report",
            "security": "Physical Security & Access Control Audit Report",
            "cost_optimization": "Cost Optimization & ROI Analysis Report",
            "health_scores": "Consolidated Facility Health Score Report",
        }
        report_title = title_map.get(report_category, "Facility Intelligence Report")
        summary_text = (
            f"{report_title} for {facility_id} ({start_dt_str} to {end_dt_str}). "
            f"Estimated Monthly Cost: ${kpis['total_estimated_operating_cost']:,.2f} USD; "
            f"Potential Annual Savings: ${kpis['estimated_annual_savings']:,.2f} USD; "
            f"Portfolio Health: {health_data['overall_portfolio_score']}/100."
        )

        payload = {
            "facilities": fac_info,
            "kpis": kpis,
            "cost_breakdown": cost_summary["charts"]["operational_cost_distribution"],
            "energy_analysis": cost_summary["analysis"]["energy"],
            "maintenance_summary": {
                "total_assets": assets_count,
                "critical_assets": critical_assets,
                "estimated_monthly_cost": cost_summary["analysis"]["maintenance"]["estimated_monthly_maintenance_cost"],
            },
            "occupancy_summary": occ_stats,
            "security_summary": {
                "total_events": sec_events_count,
                "unresolved_events": sec_unresolved,
            },
            "health_scores": health_data,
            "recommendations": recs,
            "data_disclaimer": "Simulated financial & IoT telemetry figures are explicitly labeled and estimated from configured tariffs.",
        }

        report_id = f"RPT-{uuid.uuid4().hex[:8].upper()}"
        row = FacilityReport(
            report_id=report_id,
            facility_id=facility_id,
            report_category=report_category,
            title=report_title,
            start_date=start_dt_str,
            end_date=end_dt_str,
            summary=summary_text,
            report_payload_json=json.dumps(payload),
            is_simulated=1,
            generated_at=now,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row.to_dict(include_payload=True)

    def generate_csv_bytes(self, report_dict: Dict[str, Any]) -> bytes:
        buf = io.StringIO()
        writer = csv.writer(buf)
        payload = report_dict.get("payload", {})
        kpis = payload.get("kpis", {})

        writer.writerow(["Agentic FacilityOps AI Platform - Intelligence Report"])
        writer.writerow(["Report ID", report_dict.get("report_id")])
        writer.writerow(["Title", report_dict.get("title")])
        writer.writerow(["Facility Filter", report_dict.get("facility_id")])
        writer.writerow(["Date Range", f"{report_dict.get('start_date')} to {report_dict.get('end_date')}"])
        writer.writerow(["Generated At (UTC)", report_dict.get("generated_at")])
        writer.writerow(["Data Notice", "Simulated/Estimated Financial & IoT Telemetry"])
        writer.writerow([])

        writer.writerow(["KPI Summary", "Value"])
        writer.writerow(["Total Estimated Monthly Operating Cost (USD)", kpis.get("total_estimated_operating_cost", 0)])
        writer.writerow(["Estimated Monthly Savings (USD)", kpis.get("estimated_monthly_savings", 0)])
        writer.writerow(["Estimated Annual Savings (USD)", kpis.get("estimated_annual_savings", 0)])
        writer.writerow(["Measured Actual Monthly Savings (USD)", kpis.get("actual_monthly_savings", 0)])
        writer.writerow(["Cost Reduction Opportunity (%)", kpis.get("cost_reduction_opportunity_pct", 0)])
        writer.writerow(["Active Recommendations", kpis.get("active_recommendations_count", 0)])
        writer.writerow(["Critical Alerts", kpis.get("critical_alerts_count", 0)])
        writer.writerow([])

        writer.writerow(["Cost Breakdown Category", "Estimated Monthly Cost (USD)"])
        for item in payload.get("cost_breakdown", []):
            writer.writerow([item.get("category"), item.get("cost")])
        writer.writerow([])

        writer.writerow(["Facility Health Scores", "Overall", "Energy", "Equipment", "Occupancy", "Security"])
        for f in payload.get("health_scores", {}).get("facilities", []):
            ds = f.get("domain_scores", {})
            writer.writerow([
                f.get("facility_id"),
                f.get("overall_score"),
                ds.get("energy_score"),
                ds.get("equipment_score"),
                ds.get("occupancy_score"),
                ds.get("security_score"),
            ])
        writer.writerow([])

        writer.writerow(["Rec ID", "Facility", "Category", "Title", "Priority", "Status", "Est Monthly Savings (USD)", "Est Annual Savings (USD)", "ROI (%)", "Payback (Months)"])
        for r in payload.get("recommendations", []):
            writer.writerow([
                r.get("recommendation_id"),
                r.get("facility_id"),
                r.get("category"),
                r.get("title"),
                r.get("priority"),
                r.get("status"),
                r.get("estimated_monthly_savings"),
                r.get("estimated_annual_savings"),
                r.get("roi_pct") if r.get("roi_pct") is not None else "N/A",
                r.get("payback_months") if r.get("payback_months") is not None else "N/A",
            ])

        return buf.getvalue().encode("utf-8")

    @staticmethod
    def _safe_text(val: Any) -> str:
        return str(val or "").encode("latin-1", "replace").decode("latin-1")

    def generate_pdf_bytes(self, report_dict: Dict[str, Any]) -> bytes:
        payload = report_dict.get("payload", {})
        kpis = payload.get("kpis", {})
        health = payload.get("health_scores", {})

        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)

        # Page 1: Professional Title Page
        pdf.add_page()
        pdf.set_fill_color(15, 23, 42)  # Slate-900
        pdf.rect(0, 0, 210, 75, "F")
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 22)
        pdf.set_xy(15, 22)
        pdf.cell(0, 10, "Agentic FacilityOps AI Platform", ln=True)
        pdf.set_font("Helvetica", "", 13)
        pdf.set_text_color(16, 185, 129)  # Emerald-500
        pdf.set_x(15)
        pdf.cell(0, 8, self._safe_text(report_dict.get("title")), ln=True)

        pdf.set_text_color(30, 41, 59)
        pdf.set_xy(15, 90)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "Report Metadata & Scope", ln=True)
        pdf.set_font("Helvetica", "", 10)
        meta_lines = [
            f"Report ID: {report_dict.get('report_id')}",
            f"Facility Scope: {report_dict.get('facility_id')}",
            f"Category: {report_dict.get('report_category')}",
            f"Reporting Period: {report_dict.get('start_date')} to {report_dict.get('end_date')}",
            f"Generated Timestamp (UTC): {report_dict.get('generated_at')}",
            "Data Mode: Simulated Smart Building Telemetry & Estimated Tariffs",
        ]
        for line in meta_lines:
            pdf.set_x(15)
            pdf.cell(0, 7, self._safe_text(line), ln=True)

        pdf.ln(6)
        pdf.set_x(15)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "Executive Summary", ln=True)
        pdf.set_font("Helvetica", "", 10)
        pdf.set_x(15)
        pdf.multi_cell(180, 6, self._safe_text(report_dict.get("summary")))

        # Page 2: KPIs, Cost Breakdown, Health & Recommendations
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(0, 9, "1. Executive KPI Summary", ln=True)
        pdf.set_font("Helvetica", "", 10)
        kpi_rows = [
            ("Total Estimated Monthly Operating Cost", f"${kpis.get('total_estimated_operating_cost', 0):,.2f} USD"),
            ("Estimated Monthly Savings Opportunity", f"${kpis.get('estimated_monthly_savings', 0):,.2f} USD"),
            ("Estimated Annual Savings Opportunity", f"${kpis.get('estimated_annual_savings', 0):,.2f} USD"),
            ("Measured Actual Monthly Savings", f"${kpis.get('actual_monthly_savings', 0):,.2f} USD"),
            ("Cost Reduction Opportunity", f"{kpis.get('cost_reduction_opportunity_pct', 0)}%"),
            ("Portfolio Health Score", f"{health.get('overall_portfolio_score', 0)} / 100"),
            ("Active Recommendations / Critical Alerts", f"{kpis.get('active_recommendations_count', 0)} / {kpis.get('critical_alerts_count', 0)}"),
        ]
        for label, val in kpi_rows:
            pdf.cell(110, 7, self._safe_text(label), border=1)
            pdf.cell(70, 7, self._safe_text(val), border=1, ln=True)

        pdf.ln(6)
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 9, "2. Estimated Operational Cost Breakdown", ln=True)
        pdf.set_font("Helvetica", "", 10)
        for item in payload.get("cost_breakdown", []):
            pdf.cell(110, 7, self._safe_text(item.get("category")), border=1)
            pdf.cell(70, 7, self._safe_text(f"${item.get('cost', 0):,.2f} USD"), border=1, ln=True)

        pdf.ln(6)
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 9, "3. Facility Health Analysis", ln=True)
        pdf.set_font("Helvetica", "", 9)
        for f in health.get("facilities", []):
            ds = f.get("domain_scores", {})
            line = (
                f"{f.get('facility_id')} ({f.get('facility_name', '')}): "
                f"Overall {f.get('overall_score')}/100 | "
                f"Energy {ds.get('energy_score')} | Equipment {ds.get('equipment_score')} | "
                f"Occupancy {ds.get('occupancy_score')} | Security {ds.get('security_score')}"
            )
            pdf.multi_cell(180, 6, self._safe_text(line))

        pdf.ln(5)
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 9, "4. Prioritized Cost-Optimization Recommendations", ln=True)
        pdf.set_font("Helvetica", "", 9)
        recs = payload.get("recommendations", [])
        if not recs:
            pdf.cell(0, 7, "No recommendations available for the selected filter.", ln=True)
        else:
            for r in recs[:10]:
                roi_txt = f"{r['roi_pct']}%" if r.get("roi_pct") is not None else "N/A"
                line = (
                    f"[{r.get('priority')}] {r.get('title')} ({r.get('status')}) - "
                    f"Est. ${r.get('estimated_annual_savings', 0):,.2f}/yr | ROI: {roi_txt}"
                )
                pdf.multi_cell(180, 6, self._safe_text(line))

        return bytes(pdf.output())


report_generator = ReportGenerator()
