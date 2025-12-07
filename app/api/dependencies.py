from app.services.scoring_service import ScoringService

def get_scoring_service() -> ScoringService:
    # In a real app, you might inject singletons or Mock clients here based on config
    return ScoringService()
