import pytest
from datetime import date, datetime
from unittest.mock import Mock
from app.core.models import CaptureWindowRequest
from app.services.scoring_service import ScoringService
from app.services.weather_client import WeatherData

@pytest.fixture
def mock_weather_client():
    return Mock()

@pytest.fixture
def mock_solar_client():
    return Mock()

def test_scoring_night(mock_weather_client, mock_solar_client):
    # Setup
    service = ScoringService(weather_client=mock_weather_client, solar_client=mock_solar_client)
    
    # Mock Night (-10 elevation)
    mock_solar_client.get_solar_elevation.return_value = -10.0
    mock_weather_client.get_forecast.return_value = WeatherData(rain=False, wind_speed=5.0, cloud_cover=0)
    
    req = CaptureWindowRequest(
        latitude=0, longitude=0, 
        date_range_start=date(2023, 1, 1), 
        date_range_end=date(2023, 1, 1)
    )
    
    windows = service.calculate_optimal_windows(req)
    
    # Assert
    # Should get NO windows because score is 0 and we filter 0s (impl choice) or check score if we returned all
    assert len(windows) == 0

def test_scoring_excellent(mock_weather_client, mock_solar_client):
    # Setup
    service = ScoringService(weather_client=mock_weather_client, solar_client=mock_solar_client)
    
    # Mock Excellent (>60 elevation, clear sky)
    mock_solar_client.get_solar_elevation.return_value = 65.0
    mock_weather_client.get_forecast.return_value = WeatherData(rain=False, wind_speed=2.0, cloud_cover=0)
    
    req = CaptureWindowRequest(
        latitude=0, longitude=0, 
        date_range_start=date(2023, 1, 1), 
        date_range_end=date(2023, 1, 1)
    )
    
    windows = service.calculate_optimal_windows(req)
    
    assert len(windows) > 0
    assert windows[0].quality_score == 90
    assert "Excellent" in windows[0].description

def test_scoring_rain(mock_weather_client, mock_solar_client):
    service = ScoringService(weather_client=mock_weather_client, solar_client=mock_solar_client)
    mock_solar_client.get_solar_elevation.return_value = 70.0
    # RAIN
    mock_weather_client.get_forecast.return_value = WeatherData(rain=True, wind_speed=2.0, cloud_cover=50)
    
    req = CaptureWindowRequest(
        latitude=0, longitude=0, 
        date_range_start=date(2023, 1, 1), 
        date_range_end=date(2023, 1, 1)
    )
    
    windows = service.calculate_optimal_windows(req)
    assert len(windows) == 0

def test_diffused_light_bonus(mock_weather_client, mock_solar_client):
    service = ScoringService(weather_client=mock_weather_client, solar_client=mock_solar_client)
    
    # Solar 50 (>45, <60) -> Base 70 "Good"
    # Clouds 80 (>70) -> Bonus +10 -> 80
    mock_solar_client.get_solar_elevation.return_value = 50.0
    mock_weather_client.get_forecast.return_value = WeatherData(rain=False, wind_speed=2.0, cloud_cover=80)
    
    req = CaptureWindowRequest(
        latitude=0, longitude=0, 
        date_range_start=date(2023, 1, 1), 
        date_range_end=date(2023, 1, 1)
    )
    
    windows = service.calculate_optimal_windows(req)
    assert len(windows) > 0
    assert windows[0].quality_score == 80 # 70 + 10
    assert "Diffused Light" in windows[0].description
