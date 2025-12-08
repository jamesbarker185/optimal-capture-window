from datetime import datetime, timezone
import pandas as pd
from pvlib.solarposition import get_solarposition

class SolarClient:
    def get_solar_position(self, latitude: float, longitude: float, time: datetime) -> dict:
        """
        Calculates solar position (elevation and azimuth) for a given location and time.
        """
        # Ensure time is timezone-aware (UTC if not specified)
        if time.tzinfo is None:
            time = time.replace(tzinfo=timezone.utc)
            
        # pvlib expects a pandas Timestamp or DatetimeIndex
        pd_time = pd.Timestamp(time)
        
        # Calculate position
        solpos = get_solarposition(pd_time, latitude, longitude)
        
        # Extract elevation and azimuth (solpos is a DataFrame, we want the scalars)
        # get_solarposition returns a DataFrame with columns: apparent_zenith, zenith, apparent_elevation, elevation, azimuth, equation_of_time
        # We'll use 'elevation' (uncorrected for refraction? usually apparent_elevation is better for visual, but basic 'elevation' is standard geometric)
        # The user snippet used solpos['elevation'][0]. 
        
        return {
            "elevation": float(solpos['elevation'].iloc[0]),
            "azimuth": float(solpos['azimuth'].iloc[0])
        }
