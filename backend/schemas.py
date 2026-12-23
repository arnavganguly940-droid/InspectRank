from pydantic import BaseModel, ConfigDict
from datetime import date
from typing import List


# Establishment information returned by API
class EstablishmentResponse(BaseModel):
    establishment_id: str
    facility_type: str | None = None
    risk_level: str | None = None
    latitude: float | None = None
    longitude: float | None = None

    model_config = ConfigDict(from_attributes=True)


# Request to generate an inspection plan
class InspectionPlanRequest(BaseModel):
    plan_date: date
    inspector_capacity: int = 72


# Individual establishment selected for inspection
class PlannedEstablishment(BaseModel):
    establishment_id: str
    failure_probability: float
    priority_rank: int


# Final inspection plan response
class InspectionPlanResponse(BaseModel):
    plan_date: date
    inspector_capacity: int
    total_selected: int
    establishments: List[PlannedEstablishment]