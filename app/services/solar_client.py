from datetime import datetime, timezone
import pysolar.solar

class SolarClient:
    def get_solar_elevation(self, latitude: float, longitude: float, time: datetime) -> float:
        # Pysolar expects timezone-aware datetime.
        if time.tzinfo is None:
            time = time.replace(tzinfo=timezone.utc)
            
        elevation = pysolar.solar.get_altitude(latitude, longitude, time)
        return elevation
