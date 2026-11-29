from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class AccessEventRequest(BaseModel):
    user_id: str = Field(..., description="User ID or badge holder ID (e.g. USR-1001 or UNKNOWN-999)")
    facility_id: str = Field(..., description="Target facility ID (e.g. FAC-001)")
    location: str = Field(..., description="Specific room or door location (e.g. Server Room - Floor 3)")
    zone: str = Field(..., description="Security zone (e.g. Server Room, Workspace, R&D Lab, Lobby)")
    access_type: str = Field(default="ENTRY", description="ENTRY, EXIT, or BADGE_SCAN")
    timestamp: Optional[str] = Field(default=None, description="ISO timestamp (defaults to current UTC time)")
    is_simulated: bool = Field(default=True, description="Marks whether event is from simulated RFID/card reader")

class ValidateAccessRequest(BaseModel):
    user_id: str
    facility_id: str
    zone: str

class AlertStatusUpdateRequest(BaseModel):
    status: str = Field(..., description="NEW, ACKNOWLEDGED, INVESTIGATING, or RESOLVED")
    investigation_notes: Optional[str] = Field(default=None, description="Optional investigation notes for security events")

class OccupancyAgentRequest(BaseModel):
    facility_id: str = Field(default="all", description="Facility ID or 'all'")
    forecast_hours: int = Field(default=24, ge=6, le=72)

class SecurityAgentRequest(BaseModel):
    facility_id: str = Field(default="all", description="Facility ID or 'all'")
    lookback_hours: int = Field(default=24, ge=1, le=168)
