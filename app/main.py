from fastapi import FastAPI

app = FastAPI(
    title="Optimal Capture Window Service",
    description="Microservice to determine the best drone flight windows based on solar and weather conditions.",
    version="0.1.0"
)

@app.get("/")
async def root():
    return {"message": "Optimal Capture Window Service is running"}

from app.api.routers import router as api_router
app.include_router(api_router, prefix="/api/v1")

