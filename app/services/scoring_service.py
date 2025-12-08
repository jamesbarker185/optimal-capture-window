from typing import List, Optional
from datetime import datetime, timedelta

from app.core.models import CaptureWindowRequest, TimeSlot
from app.services.weather_client import WeatherClient
from app.services.solar_client import SolarClient
from app.utils.time_utils import generate_time_intervals

class ScoringService:
    def __init__(self, weather_client: Optional[WeatherClient] = None, solar_client: Optional[SolarClient] = None):
        self.weather_client = weather_client or WeatherClient()
        self.solar_client = solar_client or SolarClient()

    async def calculate_optimal_windows(self, request: CaptureWindowRequest) -> List[TimeSlot]:
        lat = request.latitude
        lon = request.longitude
        
        raw_slots: List[TimeSlot] = []
        
        # 1. Fetch Weather Data for the entire range
        # WeatherClient is now async and fetches bulk
        weather_map = await self.weather_client.get_forecasts(
            lat, lon, request.date_range_start, request.date_range_end
        )
        
        # 2. Calculate Score for each interval
        from datetime import timezone
        for dt in generate_time_intervals(request.date_range_start, request.date_range_end, timezone_str=request.timezone):
            # Fetch Data
            # Note: dt is timezone-aware now. Weather map keys are UTC aware.
            # Convert current dt to UTC to lookup
            lookup_dt = dt.astimezone(timezone.utc)
            weather = weather_map.get(lookup_dt)
            
            # If no weather data, skip
            if not weather:
                continue

            solar_data = self.solar_client.get_solar_position(lat, lon, dt)
            elevation = solar_data['elevation']
            azimuth = solar_data['azimuth']
            
            # 1. Daylight Condition (Elevation based)
            daylight_cond = "Night"
            if elevation >= 60:
                daylight_cond = "Excellent"
            elif elevation >= 45:
                daylight_cond = "Good"
            elif elevation >= 0:
                daylight_cond = "Poor (Low Sun)"
            
            # 2. Cloud Condition
            cc = weather.cloud_cover
            if cc <= 10: cloud_cond = "Clear"
            elif cc <= 30: cloud_cond = "Mostly Clear"
            elif cc <= 70: cloud_cond = "Partly Cloudy"
            else: cloud_cond = "Overcast"
            
            # 3. Wind Strength (Beaufort Scale partial)
            ws = weather.wind_speed
            if ws < 0.5: wind_str = "Calm"
            elif ws < 1.5: wind_str = "Light Air"
            elif ws < 3.3: wind_str = "Light Breeze"
            elif ws < 5.5: wind_str = "Gentle Breeze"
            elif ws < 8.0: wind_str = "Moderate Breeze"
            elif ws < 10.8: wind_str = "Fresh Breeze"
            else: wind_str = "Strong Breeze"
            
            # 4. Diffused Light
            # Trigger if Overcast (>70%) and Sun is decently high (>45deg)
            is_diffused = (cc > 70 and elevation > 45)
            
            # 5. Calculate Score
            score = 0
            
            # Safety checks first (Rain or excessive wind)
            # Note: We still return the slot, just with low score
            unsafe = weather.rain or ws > 10.7
            
            if not unsafe:
                # Base Score from Elevation
                if elevation < 0:
                     score = 0 # Night
                elif elevation < 45:
                    score = 20
                elif elevation < 60:
                    score = 70
                else:
                    score = 90
                
                # Modifiers
                if is_diffused and score > 0:
                    score = min(score + 10, 100)
            
            # Create Slot
            slot = TimeSlot(
                start_time=dt,
                end_time=dt + timedelta(minutes=15),
                inspection_quality_score=score,
                daylight_condition=daylight_cond,
                is_day=weather.is_day,
                cloud_condition=cloud_cond,
                wind_strength=wind_str,
                diffused_light=is_diffused,
                elevation=round(elevation, 2),
                azimuth=round(azimuth, 2),
                wind_speed=round(weather.wind_speed, 2),
                cloud_cover=weather.cloud_cover,
                rain=weather.rain
            )
            raw_slots.append(slot)
            
        # 3. Aggregate Consecutive Slots
        if not raw_slots:
            return []
            
        merged_slots: List[TimeSlot] = []
        current_slot = raw_slots[0]
        
        for next_slot in raw_slots[1:]:
            # Check if compatible to merge (identical attributes except time)
            # We check scores and the categorical strings
            is_same = (
                next_slot.inspection_quality_score == current_slot.inspection_quality_score and
                next_slot.daylight_condition == current_slot.daylight_condition and
                next_slot.cloud_condition == current_slot.cloud_condition and
                next_slot.wind_strength == current_slot.wind_strength and
                next_slot.diffused_light == current_slot.diffused_light and
                next_slot.rain == current_slot.rain and
                next_slot.is_day == current_slot.is_day
            )
            
            if is_same:
                # Extend current slot
                current_slot.end_time = next_slot.end_time
            else:
                merged_slots.append(current_slot)
                current_slot = next_slot
        
        merged_slots.append(current_slot)
        
        # 4. Return all slots
        return merged_slots
