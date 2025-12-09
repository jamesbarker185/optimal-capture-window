import pytest
from datetime import date
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_fetch_default_attributes():
    # No attributes specified -> should fetch all
    payload = {
        "latitude": 34.05,
        "longitude": -118.25,
        "date_range_start": date.today().isoformat(),
        "date_range_end": date.today().isoformat(),
        "timezone": "UTC"
    }
    response = client.post("/api/v1/optimize", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert len(data["optimal_windows"]) > 0
    first_slot = data["optimal_windows"][0]
    
    # Check that everything is present
    assert first_slot["elevation"] is not None
    assert first_slot["cloud_cover"] is not None
    assert first_slot["inspection_quality_score"] is not None

def test_fetch_granular_weather():
    payload = {
        "latitude": 34.05,
        "longitude": -118.25,
        "date_range_start": date.today().isoformat(),
        "date_range_end": date.today().isoformat(),
        "timezone": "UTC",
        "include_attributes": ["cloud_cover"]
    }
    response = client.post("/api/v1/optimize", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert len(data["optimal_windows"]) > 0
    first_slot = data["optimal_windows"][0]
    
    # Cloud Cover should be present
    assert first_slot["cloud_cover"] is not None
    
    # Wind Speed should be missing (even though it's weather, it wasn't requested)
    assert first_slot["wind_speed"] is None
    
    # Solar should be missing
    assert first_slot["elevation"] is None

def test_fetch_granular_solar():
    payload = {
        "latitude": 34.05,
        "longitude": -118.25,
        "date_range_start": date.today().isoformat(),
        "date_range_end": date.today().isoformat(),
        "timezone": "UTC",
        "include_attributes": ["elevation"]
    }
    response = client.post("/api/v1/optimize", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert len(data["optimal_windows"]) > 0
    first_slot = data["optimal_windows"][0]
    
    # Elevation should be present
    assert first_slot["elevation"] is not None
    
    # We should have MANY slots because elevation changes constantly.
    # If we have only 1 slot for a whole day, that's a bug.
    assert len(data["optimal_windows"]) > 10, "Should not merge slots when elevation is changing"
    
    # Azimuth should be missing
    assert first_slot["azimuth"] is None
    
    # Weather should be missing
    assert first_slot["cloud_cover"] is None

def test_fetch_score_implies_sources():
    # Fetching score should implicitly fetch sources for calculation, 
    # BUT we strictly only return what is requested. 
    # If I request ONLY score, I should get ONLY score? 
    # Current implementation: "inspection_quality_score" triggers fetch_weather=True, fetch_solar=True
    # But checks `if is_requested("elevation")`...
    # So if I only ask for score, elevation should be None in response, but Score should be present.
    
    payload = {
        "latitude": 34.05,
        "longitude": -118.25,
        "date_range_start": date.today().isoformat(),
        "date_range_end": date.today().isoformat(),
        "timezone": "UTC",
        "include_attributes": ["inspection_quality_score"]
    }
    response = client.post("/api/v1/optimize", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert len(data["optimal_windows"]) > 0
    first_slot = data["optimal_windows"][0]
    
    assert first_slot["inspection_quality_score"] is not None
    assert first_slot["elevation"] is None
    assert first_slot["cloud_cover"] is None
