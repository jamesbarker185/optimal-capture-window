import logging
import sys
from app.core.config import settings

def setup_logging():
    """
    Configure logging for the application.
    """
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    
    # Create logger
    logger = logging.getLogger("optimal_capture_window")
    logger.setLevel(log_level)
    
    # Create console handler
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    handler.setFormatter(formatter)
    
    # Add handler if not already present to avoid duplicates
    if not logger.handlers:
        logger.addHandler(handler)
        
    # Also configure uvicorn loggers to respect our format/level if needed
    # but initially just setting up our app logger is sufficient.
    
    return logger

logger = setup_logging()
