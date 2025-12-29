from typing import Dict, Any, Optional
from datetime import datetime
from fastapi import HTTPException

import dependencies
from ml.ml_classifier import get_ml_status, preload_ml_models, MLConfig
from memory.memory import ModerationMemoryManager

async def get_system_health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "database": "connected" if dependencies.db else "disconnected"
    }

async def get_ml_system_status():
    """Get ML classifier status and configuration."""
    status = get_dependencies.ml_status()
    status["startup_status"] = dependencies.ml_status
    return status

async def reload_ml_models():
    """Reload ML models (admin only)."""
    if not MLConfig.is_ml_enabled():
        return {
            "status": "skipped",
            "message": "ML models are disabled (USE_ML_MODELS=false)"
        }

    result = preload_ml_models()
    return result

async def get_user_public_profile(user_id: str):
    """Get user profile by ID."""
    try:
        user = dependencies.db.get_user_profile(user_id)

        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        return user

    except HTTPException:
        raise
    except Exception as e:
        dependencies.logger.error(f"Error retrieving user: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def get_system_statistics():
    """Get system statistics."""
    try:
        stats = dependencies.db.get_statistics()

        # Add memory statistics
        memory_manager = ModerationMemoryManager()
        memory_stats = memory_manager.get_statistics()

        # Add HITL queue statistics
        hitl_stats = {
            "pending_reviews": len(dependencies.hitl_pending_reviews),
            "by_priority": {
                "critical": sum(1 for s in dependencies.hitl_pending_reviews.values() if s.get("hitl_priority") == "critical"),
                "high": sum(1 for s in dependencies.hitl_pending_reviews.values() if s.get("hitl_priority") == "high"),
                "medium": sum(1 for s in dependencies.hitl_pending_reviews.values() if s.get("hitl_priority") == "medium"),
                "low": sum(1 for s in dependencies.hitl_pending_reviews.values() if s.get("hitl_priority") == "low"),
            }
        }

        return {
            "database": stats,
            "memory": memory_stats,
            "hitl": hitl_stats,
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        dependencies.logger.error(f"Error retrieving statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))
