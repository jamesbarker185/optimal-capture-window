import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.api.dependencies import get_scoring_service
from app.core.models import TimeSlot
from datetime import date, timedelta, datetime
from unittest.mock import AsyncMock

client = TestClient(app)

async def mock_get_scoring_service():
    mock_service = AsyncMock()
    # Mock return value for calculate_optimal_windows
    mock_service.calculate_optimal_windows.return_value = [
        TimeSlot(
            start_time=datetime.now(),
            end_time=datetime.now() + timedelta(minutes=15),
            elevation=65.0,
            wind_speed=2.0,
            cloud_cover=0,
            rain=False,
            is_day=True,
            daylight_condition="Excellent",
            cloud_condition="Clear",
            wind_strength="Light Breeze",
            diffused_light=False,
            azimuth=180.0,
            inspection_quality_score=90
        )
    ]
    return mock_service

@pytest.fixture(autouse=True)
def override_dependency():
    app.dependency_overrides[get_scoring_service] = mock_get_scoring_service
    yield
    app.dependency_overrides = {}

def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_optimize_endpoint():
    today = date.today()
    payload = {
        "latitude": 37.7749,
        "longitude": -122.4194,
        "date_range_start": str(today),
        "date_range_end": str(today + timedelta(days=1))
    }
    response = client.post("/api/v1/optimize", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "request_id" in data
    assert "optimal_windows" in data
    assert isinstance(data["optimal_windows"], list)
    assert len(data["optimal_windows"]) > 0
    # Check for new fields
    window = data["optimal_windows"][0]
    assert "elevation" in window
    assert "wind_speed" in window
    assert "cloud_cover" in window
    assert "rain" in window
