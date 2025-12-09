from typing import List, Optional
from datetime import datetime, timedelta

from app.core.models import CaptureWindowRequest, TimeSlot
from app.services.weather_client import WeatherClient
from app.services.solar_client import SolarClient
from app.core.config import settings
from app.core.logging import logger
from app.utils.time_utils import generate_time_intervals

class ScoringService:
    def __init__(self, weather_client: Optional[WeatherClient] = None, solar_client: Optional[SolarClient] = None):
        self.weather_client = weather_client or WeatherClient()
        self.solar_client = solar_client or SolarClient()
        logger.info("ScoringService initialized")

    async def calculate_optimal_windows(self, request: CaptureWindowRequest) -> List[TimeSlot]:
        lat = request.latitude
        lon = request.longitude
        
    async def calculate_optimal_windows(self, request: CaptureWindowRequest) -> List[TimeSlot]:
        lat = request.latitude
        lon = request.longitude
        
        attrs = request.include_attributes
        
        # Define Attribute Groups
        WEATHER_ATTRS = {
            "cloud_cover", "wind_speed", "rain", "cloud_condition", 
            "wind_strength", "is_day", "diffused_light"
        }
        SOLAR_ATTRS = {
            "elevation", "azimuth", "daylight_condition", 
            "diffused_light" # diffused_light needs both
        }
        
        # Determine what to fetch
        fetch_weather = True
        fetch_solar = True
        
        # If specific attributes requested
        if attrs is not None and len(attrs) > 0:
            requested_set = set(attrs)
            
            # Special case: inspection_quality_score needs everything
            if "inspection_quality_score" in requested_set:
                fetch_weather = True
                fetch_solar = True
            else:
                # Check intersection
                fetch_weather = len(requested_set.intersection(WEATHER_ATTRS)) > 0
                fetch_solar = len(requested_set.intersection(SOLAR_ATTRS)) > 0
        else:
            # Default: Fetch All
            fetch_weather = True
            fetch_solar = True

        raw_slots: List[TimeSlot] = []
        
        # 1. Fetch Weather Data (Conditional)
        weather_map = {}
        if fetch_weather:
            weather_map = await self.weather_client.get_forecasts(
                lat, lon, request.date_range_start, request.date_range_end
            )
        
        # 2. Iterate intervals
        from datetime import timezone
        import time

        for dt in generate_time_intervals(request.date_range_start, request.date_range_end, timezone_str=request.timezone):
            t_start = time.perf_counter()

            # Init vars
            weather = None
            elevation = None
            azimuth = None
            daylight_cond = None
            cloud_cond = None
            wind_str = None
            is_diffused = None
            score = None
            
            # --- Weather ---
            if fetch_weather:
                lookup_dt = dt.astimezone(timezone.utc)
                weather = weather_map.get(lookup_dt)
                
                if weather:
                    # Cloud Condition
                    cc = weather.cloud_cover
                    if cc <= 10: cloud_cond = "Clear"
                    elif cc <= 30: cloud_cond = "Mostly Clear"
                    elif cc <= 70: cloud_cond = "Partly Cloudy"
                    else: cloud_cond = "Overcast"
                    
                    # Wind Strength
                    ws = weather.wind_speed
                    if ws < 0.5: wind_str = "Calm"
                    elif ws < 1.5: wind_str = "Light Air"
                    elif ws < 3.3: wind_str = "Light Breeze"
                    elif ws < 5.5: wind_str = "Gentle Breeze"
                    elif ws < 8.0: wind_str = "Moderate Breeze"
                    elif ws < 10.8: wind_str = "Fresh Breeze"
                    else: wind_str = "Strong Breeze"

            # --- Solar ---
            if fetch_solar:
                solar_data = self.solar_client.get_solar_position(lat, lon, dt)
                elevation = solar_data['elevation']
                azimuth = solar_data['azimuth']
                
                # Daylight Condition
                daylight_cond = "Night"
                if elevation >= 60:
                    daylight_cond = "Excellent"
                elif elevation >= 45:
                    daylight_cond = "Good"
                elif elevation >= 0:
                    daylight_cond = "Poor (Low Sun)"

            # --- Scoring ---
            # Score calculated only if requested OR if default (attrs is None)
            possible_to_score = (fetch_weather and weather) and (fetch_solar and elevation is not None)
            should_score = (attrs is None) or ("inspection_quality_score" in attrs) or (len(attrs) == 0)
            
            if possible_to_score and should_score:
                # Diffused Light (requires both)
                is_diffused = (weather.cloud_cover > 70 and elevation > 45)
                
                score = 0
                unsafe = weather.rain or weather.wind_speed > 10.7
                
                if not unsafe:
                    if elevation < 0:
                         score = 0
                    elif elevation < 45:
                        score = 20
                    elif elevation < 60:
                        score = 70
                    else:
                        score = 90
                    
                    if is_diffused and score > 0:
                        score = min(score + 10, 100)
            
            t_end = time.perf_counter()
            proc_time = (t_end - t_start) * 1000.0

            # Create Slot with optional fields
            slot = TimeSlot(
                start_time=dt,
                end_time=dt + timedelta(minutes=15),
                processing_time_ms=proc_time
            )
            
            # Helper to check if field should be included
            def is_requested(field):
                return attrs is None or len(attrs) == 0 or field in attrs

            if fetch_solar and elevation is not None:
                if is_requested("elevation"): slot.elevation = round(elevation, 2)
                if is_requested("azimuth"): slot.azimuth = round(azimuth, 2)
                if is_requested("daylight_condition"): slot.daylight_condition = daylight_cond

            if fetch_weather and weather:
                if is_requested("cloud_cover"): slot.cloud_cover = weather.cloud_cover
                if is_requested("wind_speed"): slot.wind_speed = round(weather.wind_speed, 2)
                if is_requested("rain"): slot.rain = weather.rain
                if is_requested("is_day"): slot.is_day = weather.is_day
                if is_requested("cloud_condition"): slot.cloud_condition = cloud_cond
                if is_requested("wind_strength"): slot.wind_strength = wind_str
                
            if possible_to_score:
                 # diffused_light is a derived property
                 if is_requested("diffused_light"): slot.diffused_light = is_diffused
            
            if possible_to_score and should_score:
                slot.inspection_quality_score = score

            raw_slots.append(slot)
            
        logger.info(f"Calculated {len(raw_slots)} raw slots")
        
        # 3. Aggregate Consecutive Slots
        if not raw_slots:
            return []
            
        merged_slots: List[TimeSlot] = []
        current_slot = raw_slots[0]
        
        for next_slot in raw_slots[1:]:
            # Check if compatible to merge (identical attributes except time)
            # compare all optional fields
            # We must compare ANY field that is not None. 
            # If a field is None in both, it's equal.
            
            # Helper to safely compare optional floats
            def is_substantially_equal(v1, v2):
                 if v1 is None and v2 is None: return True
                 if v1 is None or v2 is None: return False
                 return v1 == v2

            is_same = (
                next_slot.inspection_quality_score == current_slot.inspection_quality_score and
                next_slot.daylight_condition == current_slot.daylight_condition and
                next_slot.cloud_condition == current_slot.cloud_condition and
                next_slot.wind_strength == current_slot.wind_strength and
                next_slot.diffused_light == current_slot.diffused_light and
                next_slot.rain == current_slot.rain and
                next_slot.is_day == current_slot.is_day and
                # Granular attributes
                is_substantially_equal(next_slot.elevation, current_slot.elevation) and
                is_substantially_equal(next_slot.azimuth, current_slot.azimuth) and
                is_substantially_equal(next_slot.cloud_cover, current_slot.cloud_cover) and
                is_substantially_equal(next_slot.wind_speed, current_slot.wind_speed)
            )
            
            if is_same:
                current_slot.end_time = next_slot.end_time
                current_slot.processing_time_ms += next_slot.processing_time_ms
            else:
                merged_slots.append(current_slot)
                current_slot = next_slot
        
        merged_slots.append(current_slot)
        
        return merged_slots
