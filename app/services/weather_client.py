from datetime import datetime
from typing import NamedTuple
import random

class WeatherData(NamedTuple):
    rain: bool
    wind_speed: float  # m/s
    cloud_cover: int   # 0-100%

class WeatherClient:
    def get_forecast(self, latitude: float, longitude: float, time: datetime) -> WeatherData:
        # Mock logic: Return safe conditions most of the time to allow testing
        # 10% chance of rain, random wind 0-15m/s, random cloud 0-100
        
        # Use simple deterministic hash for stability in basic tests if needed, or random
        # For now, random but weighted towards "Good"
        
        is_rain = random.random() < 0.1
        wind = random.uniform(0, 12) # 0 to 12 m/s (some bad days)
        clouds = random.randint(0, 100)
        
        return WeatherData(rain=is_rain, wind_speed=wind, cloud_cover=clouds)
