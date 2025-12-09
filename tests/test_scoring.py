import pytest
from datetime import date, datetime, time, timedelta, timezone
from unittest.mock import Mock, AsyncMock
from app.core.models import CaptureWindowRequest
from app.services.scoring_service import ScoringService
from app.services.weather_client import WeatherData

@pytest.fixture
def mock_weather_client():
    client = Mock()
    client.get_forecasts = AsyncMock()
    return client

@pytest.fixture
def mock_solar_client():
    return Mock()

@pytest.mark.anyio
async def test_scoring_night(mock_weather_client, mock_solar_client):
    # Setup
    service = ScoringService(weather_client=mock_weather_client, solar_client=mock_solar_client)
    
    # Mock Night (-10 elevation)
    mock_solar_client.get_solar_position.return_value = {'elevation': -10.0, 'azimuth': 0.0}
    
    start_date = date(2023, 1, 1)
    # Populate weather map for one interval
    dt = datetime.combine(start_date, time(0, 0)).replace(tzinfo=timezone.utc)
    # Return safe weather
    weather_map = {
        dt: WeatherData(rain=False, wind_speed=5.0, cloud_cover=0, is_day=False)
    }
    # Important: get_forecasts must return the map
    mock_weather_client.get_forecasts.return_value = weather_map
    
    req = CaptureWindowRequest(
        latitude=0, longitude=0, 
        date_range_start=start_date, 
        date_range_end=start_date
    )
    
    windows = await service.calculate_optimal_windows(req)
    
    # Assert
    # Now returned, but score 0
    assert len(windows) > 0
    assert windows[0].inspection_quality_score == 0
    assert windows[0].daylight_condition == "Night"

@pytest.mark.anyio
async def test_scoring_excellent(mock_weather_client, mock_solar_client):
    # Setup
    service = ScoringService(weather_client=mock_weather_client, solar_client=mock_solar_client)
    
    # Mock Excellent (>60 elevation, clear sky)
    mock_solar_client.get_solar_position.return_value = {'elevation': 65.0, 'azimuth': 180.0}
    
    start_date = date(2023, 1, 1)
    dt = datetime.combine(start_date, time(12, 0)).replace(tzinfo=timezone.utc) # noon
    
    weather_map = {
        dt: WeatherData(rain=False, wind_speed=2.0, cloud_cover=0, is_day=True)
    }
    mock_weather_client.get_forecasts.return_value = weather_map
    
    req = CaptureWindowRequest(
        latitude=0, longitude=0, 
        date_range_start=start_date, 
        date_range_end=start_date
    )
    
    windows = await service.calculate_optimal_windows(req)
    
    assert len(windows) > 0
    # Find the window for our target time
    target_window = next((w for w in windows if w.start_time == dt), None)
    assert target_window is not None
    assert target_window.inspection_quality_score == 90
    assert target_window.daylight_condition == "Excellent"
    
    # Validate flattened fields
    assert target_window.elevation == 65.0
    assert target_window.azimuth == 180.0
    assert target_window.wind_speed == 2.0
    assert target_window.cloud_cover == 0
    assert target_window.rain is False
    assert target_window.is_day is True
    assert target_window.processing_time_ms >= 0.0

@pytest.mark.anyio
async def test_scoring_rain(mock_weather_client, mock_solar_client):
    service = ScoringService(weather_client=mock_weather_client, solar_client=mock_solar_client)
    mock_solar_client.get_solar_position.return_value = {'elevation': 70.0, 'azimuth': 180.0}
    
    start_date = date(2023, 1, 1)
    dt = datetime.combine(start_date, time(12, 0)).replace(tzinfo=timezone.utc)
    
    weather_map = {
        dt: WeatherData(rain=True, wind_speed=2.0, cloud_cover=50, is_day=True)
    }
    mock_weather_client.get_forecasts.return_value = weather_map
    
    req = CaptureWindowRequest(
        latitude=0, longitude=0, 
        date_range_start=start_date, 
        date_range_end=start_date
    )
    
    windows = await service.calculate_optimal_windows(req)
    # Score 0 for rain, but still returned
    assert len(windows) > 0
    
    # Find the window for our target time
    target_window = next((w for w in windows if w.start_time == dt), None)
    assert target_window is not None
    assert target_window.inspection_quality_score == 0

@pytest.mark.anyio
async def test_diffused_light_bonus(mock_weather_client, mock_solar_client):
    service = ScoringService(weather_client=mock_weather_client, solar_client=mock_solar_client)
    
    # Solar 50 (>45, <60) -> Base 70 "Good"
    # Clouds 80 (>70) -> Bonus +10 -> 80
    mock_solar_client.get_solar_position.return_value = {'elevation': 50.0, 'azimuth': 180.0}
    
    start_date = date(2023, 1, 1)
    dt = datetime.combine(start_date, time(12, 0)).replace(tzinfo=timezone.utc)
    
    weather_map = {
        dt: WeatherData(rain=False, wind_speed=2.0, cloud_cover=80, is_day=True)
    }
    mock_weather_client.get_forecasts.return_value = weather_map
    
    req = CaptureWindowRequest(
        latitude=0, longitude=0, 
        date_range_start=start_date, 
        date_range_end=start_date
    )
    
    windows = await service.calculate_optimal_windows(req)
    # Find the window for our target time
    target_window = next((w for w in windows if w.start_time == dt), None)
    assert target_window is not None

    assert target_window.inspection_quality_score == 80 # 70 + 10
    assert target_window.diffused_light is True
    assert target_window.cloud_cover == 80  
