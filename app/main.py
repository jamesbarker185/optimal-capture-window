from fastapi import FastAPI

app = FastAPI(
    title="Optimal Capture Window Service",
    description="Microservice to determine the best drone flight windows based on solar and weather conditions.",
    version="0.1.0"
)

from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.api.routers import router as api_router
app.include_router(api_router, prefix="/api/v1")

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def root():
    return FileResponse('static/index.html')

