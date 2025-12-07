from datetime import date, datetime, timedelta, time

def generate_time_intervals(start_date: date, end_date: date, interval_minutes: int = 15):
    """
    Generator that yields datetime objects from start_date (00:00) to end_date (23:59)
    in steps of interval_minutes.
    """
    start_dt = datetime.combine(start_date, time.min)
    end_dt = datetime.combine(end_date, time.max)
    
    current_dt = start_dt
    delta = timedelta(minutes=interval_minutes)
    
    while current_dt <= end_dt:
        yield current_dt
        current_dt += delta
