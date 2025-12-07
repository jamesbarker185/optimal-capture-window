from pydantic import BaseModel, Field
from datetime import date, datetime
from typing import List, Optional, Any

class CaptureWindowRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90, description="Target Latitude")
    longitude: float = Field(..., ge=-180, le=180, description="Target Longitude")
    date_range_start: date
    date_range_end: date

class TimeSlot(BaseModel):
    start_time: datetime
    end_time: datetime
    quality_score: int = Field(..., ge=0, le=100)
    description: str
    details: Optional[dict[str, Any]] = None

class CaptureWindowResponse(BaseModel):
    request_id: str
    optimal_windows: List[TimeSlot]
