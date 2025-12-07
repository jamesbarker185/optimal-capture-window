from fastapi.testclient import TestClient
from app.main import app
from datetime import date, timedelta

client = TestClient(app)

def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Optimal Capture Window Service is running"}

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
