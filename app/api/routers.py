from fastapi import APIRouter, Depends
from app.core.models import CaptureWindowRequest, CaptureWindowResponse
from app.services.scoring_service import ScoringService
from app.api.dependencies import get_scoring_service
import uuid

router = APIRouter()

@router.post("/optimize", response_model=CaptureWindowResponse, summary="Calculate Optimal Capture Windows")
async def calculate_optimal_windows(
    request: CaptureWindowRequest,
    service: ScoringService = Depends(get_scoring_service)
):
    """
    Determine the best time to fly based on lighting and weather.
    """
    windows = await service.calculate_optimal_windows(request)
    
    return CaptureWindowResponse(
        request_id=str(uuid.uuid4()),
        optimal_windows=windows
    )
