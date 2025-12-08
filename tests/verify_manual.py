import requests
import json
from datetime import date

url = "http://127.0.0.1:8000/api/v1/optimize"
data = {
    "latitude": 2.9, 
    "longitude": 101.6, 
    "date_range_start": str(date.today()), 
    "date_range_end": str(date.today()), 
    "timezone": "Asia/Kuala_Lumpur"
}

try:
    response = requests.post(url, json=data)
    response.raise_for_status()
    print(json.dumps(response.json(), indent=2))
except Exception as e:
    print(f"Error: {e}")
    if hasattr(e, 'response') and e.response:
        print(e.response.text)
