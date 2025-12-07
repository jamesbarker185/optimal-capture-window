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

    def calculate_optimal_windows(self, request: CaptureWindowRequest) -> List[TimeSlot]:
        lat = request.latitude
        lon = request.longitude
        
        raw_slots: List[TimeSlot] = []
        
        # 1. Calculate Score for each interval
        for dt in generate_time_intervals(request.date_range_start, request.date_range_end):
            # Fetch Data
            weather = self.weather_client.get_forecast(lat, lon, dt)
            elevation = self.solar_client.get_solar_elevation(lat, lon, dt)
            
            # Helper logic
            score = 0
            desc = "Unsafe"
            
            # Rules
            # Safety
            if weather.rain or weather.wind_speed > 10.0:
                score = 0
                desc = "Unsafe (Weather)"
                if weather.rain: desc += " - Rain"
                if weather.wind_speed > 10.0: desc += f" - Wind {weather.wind_speed:.1f}m/s"
            
            elif elevation < 0:
                score = 0
                desc = "Night"
            
            else:
                # Base Solar Score
                if elevation < 45:
                    score = 20
                    desc = "Poor (Low Sun)"
                elif 45 <= elevation < 60:
                    score = 70
                    desc = "Good"
                else: # >= 60
                    score = 90
                    desc = "Excellent"
                
                # Cloud Modifier
                if score > 0 and weather.cloud_cover > 70 and elevation > 45:
                    score = min(score + 10, 100)
                    desc += " + Diffused Light"
            
            slot = TimeSlot(
                start_time=dt,
                end_time=dt + timedelta(minutes=15),
                quality_score=score,
                description=desc,
                details={
                    "elevation": round(elevation, 2),
                    "wind_speed": round(weather.wind_speed, 2),
                    "cloud_cover": weather.cloud_cover,
                    "rain": weather.rain
                }
            )
            raw_slots.append(slot)
            
        # 2. Aggregate Consecutive Slots
        if not raw_slots:
            return []
            
        merged_slots: List[TimeSlot] = []
        current_slot = raw_slots[0]
        
        for next_slot in raw_slots[1:]:
            # Check if compatible to merge (same score and description)
            # Optional: Allow merging if score is distinct? Requirement says "ranked by quality_score".
            # Better to keep distinct scores separate.
            if next_slot.quality_score == current_slot.quality_score and next_slot.description == current_slot.description:
                # Extend current slot
                current_slot.end_time = next_slot.end_time
            else:
                merged_slots.append(current_slot)
                current_slot = next_slot
        
        merged_slots.append(current_slot)
        
        # 3. Filter out Score 0 (Instruction says "Best time to fly", usually implies excluding No-Go? 
        # But "Output: TimeSlots ranked". If all are 0, we can return them as "Unsafe" or filter. 
        # I'll keep non-zero scores OR return all? 
        # Requirement: "Output: A JSON response of TimeSlots ranked by a quality_score (0-100)"
        # I'll return Only viable slots (>0) to reduce noise, or maybe top N?
        # Let's return only slots > 0 to be helpful. 
        
        viable_slots = [s for s in merged_slots if s.quality_score > 0]
        
        # 4. Rank
        viable_slots.sort(key=lambda x: x.quality_score, reverse=True)
        
        return viable_slots
