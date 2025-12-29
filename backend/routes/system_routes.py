from fastapi import APIRouter
from controllers import system_controller

router = APIRouter(tags=["System"])

@router.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Content Moderation & Community Safety API",
        "version": "1.0.0",
        "status": "operational"
    }

@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return await system_controller.get_system_health()

@router.get("/api/ml/status")
async def ml_status_endpoint():
    """Get ML classifier status and configuration."""
    return await system_controller.get_ml_system_status()

@router.post("/api/ml/reload")
async def ml_reload_endpoint():
    """Reload ML models."""
    return await system_controller.reload_ml_models()

@router.get("/api/users/{user_id}")
async def get_user_profile(user_id: str):
    """Get user profile by ID."""
    return await system_controller.get_user_public_profile(user_id)

@router.get("/api/statistics")
async def get_statistics():
    """Get system statistics."""
    return await system_controller.get_system_statistics()
