from pydantic import BaseModel, Field
from datetime import date, datetime
from typing import List, Optional, Any

class CaptureWindowRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90, description="Target Latitude")
    longitude: float = Field(..., ge=-180, le=180, description="Target Longitude")
    date_range_start: date
    date_range_end: date
    timezone: str = "UTC"
    include_attributes: Optional[List[str]] = None

class TimeSlot(BaseModel):
    start_time: datetime
    end_time: datetime
    # Metrics (Optional depending on request)
    inspection_quality_score: Optional[int] = Field(None, ge=0, le=100)
    
    # Solar Data (Optional)
    daylight_condition: Optional[str] = None
    elevation: Optional[float] = None
    azimuth: Optional[float] = None
    diffused_light: Optional[bool] = None
    
    # Weather Data (Optional)
    cloud_condition: Optional[str] = None
    wind_strength: Optional[str] = None
    wind_speed: Optional[float] = None
    cloud_cover: Optional[int] = None
    rain: Optional[bool] = None
    is_day: Optional[bool] = None

    processing_time_ms: float = 0.0

class CaptureWindowResponse(BaseModel):
    request_id: str
    optimal_windows: List[TimeSlot]
