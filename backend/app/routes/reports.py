from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db, FacilityReport
from app.services.report_generator import report_generator
from app.schemas.orchestration_reports import ReportGenerateRequest

router = APIRouter(prefix="/reports", tags=["Facility Intelligence Reports (M4)"])


@router.post("/generate")
def generate_facility_report(
    req: ReportGenerateRequest = ReportGenerateRequest(),
    db: Session = Depends(get_db),
):
    return report_generator.generate_report(
        db=db,
        facility_id=req.facility_id,
        report_category=req.report_category,
        start_date=req.start_date,
        end_date=req.end_date,
    )


@router.get("")
def list_reports(
    facility_id: str = Query("all"),
    report_category: str = Query("all"),
    limit: int = Query(30, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = db.query(FacilityReport)
    if facility_id and facility_id.lower() != "all":
        q = q.filter(FacilityReport.facility_id == facility_id)
    if report_category and report_category.lower() != "all":
        q = q.filter(FacilityReport.report_category == report_category)
    rows = q.order_by(FacilityReport.generated_at.desc()).limit(limit).all()
    return [r.to_dict(include_payload=False) for r in rows]


@router.get("/{report_id}")
def get_report_detail(report_id: str, db: Session = Depends(get_db)):
    row = db.query(FacilityReport).filter(FacilityReport.report_id == report_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Report not found")
    return row.to_dict(include_payload=True)


@router.get("/{report_id}/download")
def download_report(
    report_id: str,
    format: str = Query("csv", description="csv or pdf"),
    db: Session = Depends(get_db),
):
    row = db.query(FacilityReport).filter(FacilityReport.report_id == report_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Report not found")

    report_dict = row.to_dict(include_payload=True)
    fmt = format.strip().lower()

    if fmt == "csv":
        content = report_generator.generate_csv_bytes(report_dict)
        return Response(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{report_id}.csv"'},
        )
    elif fmt == "pdf":
        content = report_generator.generate_pdf_bytes(report_dict)
        return Response(
            content=content,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{report_id}.pdf"'},
        )
    else:
        raise HTTPException(status_code=400, detail="Unsupported format. Use 'csv' or 'pdf'.")
