from pydantic import BaseModel, Field
from typing import Optional

class CostOptimizationRunRequest(BaseModel):
    facility_id: str = Field(default="all", description="Facility ID ('FAC-001', 'FAC-002', or 'all')")
    days: int = Field(default=30, ge=7, le=365, description="Lookback window in days")

class RecommendationUpdateRequest(BaseModel):
    status: Optional[str] = Field(default=None, description="NEW, APPROVED, IN_PROGRESS, COMPLETED, or REJECTED")
    priority: Optional[str] = Field(default=None, description="Low, Medium, High, or Critical")
    responsible_person: Optional[str] = Field(default=None, description="Assigned owner")
    actual_monthly_savings: Optional[float] = Field(default=None, ge=0, description="Measured actual monthly savings (USD)")
    actor: str = Field(default="Facility Manager", description="Person performing the update")
    notes: Optional[str] = Field(default=None, description="Audit log note")
