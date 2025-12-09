import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "Optimal Capture Window Service"
    VERSION: str = "0.1.0"
    DESCRIPTION: str = "Microservice to determine the best drone flight windows based on solar and weather conditions."
    
    API_V1_STR: str = "/api/v1"
    
    # Defaults
    DEFAULT_TIMEZONE: str = "UTC"
    
    # External APIs (placeholder for now, can be overridden by env vars)
    OPEN_METEO_URL: str = "https://api.open-meteo.com/v1/forecast"
    
    # Logging
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
