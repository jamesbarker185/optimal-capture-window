from datetime import date, datetime, timedelta, timezone
from typing import Dict, NamedTuple, Optional
import httpx

class WeatherData(NamedTuple):
    rain: bool
    wind_speed: float  # m/s
    cloud_cover: int   # 0-100%
    is_day: bool

class WeatherClient:
    BASE_URL = "https://api.open-meteo.com/v1/forecast"

    async def get_forecasts(self, latitude: float, longitude: float, start_date: date, end_date: date) -> Dict[datetime, WeatherData]:
        # Extend range by 1 day on each side to ensure coverage for timezone offsets
        # e.g. requesting 2025-12-08 Local (UTC+8) requires 2025-12-07 16:00 UTC
        from datetime import timedelta
        # Safe import inside method or move to top if preferred, but existing code has imports at top. 
        # I'll rely on existing or just use timedelta if imported? It is not imported.
        # Let's check imports. from datetime import date, datetime is there. 
        # I will use timedelta from datetime? No, timedelta is in datetime module but usually imported separately.
        # I'll just add the buffer in the call.
        
        # Actually, let's just do the +/- at the params construction.
        # I'll import timedelta inside or assume I can use it if I add it to top... 
        # safest is to use valid python. I will create new date objects.
        # Start - 1 day
        real_start = start_date - timedelta(days=1)
        real_end = end_date + timedelta(days=1)

        params = {
            "latitude": latitude,
            "longitude": longitude,
            "start_date": real_start.isoformat(),
            "end_date": real_end.isoformat(),
            "minutely_15": "rain,cloud_cover,wind_speed_10m,is_day",
            "timezone": "UTC"
        }

        async with httpx.AsyncClient() as client:
            response = await client.get(self.BASE_URL, params=params)
            response.raise_for_status()
            data = response.json()

        # Parse minutely_15 data
        minutely = data.get("minutely_15", {})
        times = minutely.get("time", [])
        rain_vals = minutely.get("rain", [])
        cloud_vals = minutely.get("cloud_cover", [])
        wind_vals = minutely.get("wind_speed_10m", [])
        is_day_vals = minutely.get("is_day", [])

        results = {}
        from datetime import timezone
        for i, time_str in enumerate(times):
            # OpenMeteo returns ISO8601 strings usually without Z if timezone is UTC but requested as UTC
            # E.g., "2023-10-27T00:00"
            # specific format depends on response, usually simple iso
            # We'll parse it to datetime and FORCE UTC.
            # Note: fromisoformat handles "YYYY-MM-DDTHH:MM" well.
            dt = datetime.fromisoformat(time_str).replace(tzinfo=timezone.utc)
            
            # Rain in openmeteo is mm. If > 0 it is raining.
            is_rain = (rain_vals[i] or 0) > 0
            
            results[dt] = WeatherData(
                rain=is_rain,
                wind_speed=float(wind_vals[i] or 0.0),
                cloud_cover=int(cloud_vals[i] or 0),
                is_day=bool(is_day_vals[i]) if i < len(is_day_vals) else False
            )
            
        return results
