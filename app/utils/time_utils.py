from datetime import date, datetime, timedelta, time

from zoneinfo import ZoneInfo

def generate_time_intervals(start_date: date, end_date: date, interval_minutes: int = 15, timezone_str: str = "UTC"):
    """
    Generator that yields datetime objects from start_date (00:00) to end_date (23:59)
    in the specified timezone, in steps of interval_minutes.
    """
    try:
        tz = ZoneInfo(timezone_str)
    except Exception:
        tz = ZoneInfo("UTC") # Fallback

    # Create start/end at 00:00/23:59:59 in the target timezone
    start_dt = datetime.combine(start_date, time.min).replace(tzinfo=tz)
    # We want to include the whole last day
    # safely handle end_date 23:59 equivalent
    # simpler to just go until we cross into the next day
    
    # Let's stick to the previous logic but timezone aware
    end_dt = datetime.combine(end_date, time.max).replace(tzinfo=tz) # 23:59:59.999999
    
    current_dt = start_dt
    delta = timedelta(minutes=interval_minutes)
    
    while current_dt <= end_dt:
        yield current_dt
        current_dt += delta
