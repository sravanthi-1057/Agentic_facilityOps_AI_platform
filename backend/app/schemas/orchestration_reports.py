from pydantic import BaseModel, Field
from typing import List, Optional, Dict

class OrchestrationRunRequest(BaseModel):
    facility_id: str = Field(default="all", description="Facility ID or 'all'")
    selected_agents: Optional[List[str]] = Field(
        default=None,
        description="Subset of agents to run: energy, maintenance, occupancy, security, cost_optimization. Defaults to all 5."
    )

class ReportGenerateRequest(BaseModel):
    facility_id: str = Field(default="all", description="Facility ID or 'all'")
    report_category: str = Field(
        default="executive_summary",
        description="executive_summary, energy, maintenance, occupancy, security, cost_optimization, health_scores"
    )
    start_date: Optional[str] = Field(default=None, description="ISO start date YYYY-MM-DD")
    end_date: Optional[str] = Field(default=None, description="ISO end date YYYY-MM-DD")

class HealthWeightsRequest(BaseModel):
    energy: float = Field(default=0.30, ge=0.0, le=1.0)
    equipment: float = Field(default=0.30, ge=0.0, le=1.0)
    occupancy: float = Field(default=0.20, ge=0.0, le=1.0)
    security: float = Field(default=0.20, ge=0.0, le=1.0)
