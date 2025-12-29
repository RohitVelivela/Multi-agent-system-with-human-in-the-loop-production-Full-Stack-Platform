import os
import logging
from typing import Dict, Any, List
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from database.moderation_db import ModerationDatabase
from database.auth_db import AuthDatabase
from core.models import ContentState

# Global instances (will be initialized in main.py lifespan)
db: ModerationDatabase = None
auth_db: AuthDatabase = None
workflow = None
ml_status: Dict[str, Any] = {}

# Security scheme for authentication
security = HTTPBearer()

# In-memory store for pending HITL reviews (in production, use Redis or database)
hitl_pending_reviews: Dict[str, ContentState] = {}

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════════════════════
# Authentication Dependencies
# ═══════════════════════════════════════════════════════════════════════════════

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict[str, Any]:
    """Verify token and return current user."""
    token = credentials.credentials
    # Ensure auth_db is initialized
    if auth_db is None:
        logger.error("❌ AUTH_DB IS NONE - Server startup did not complete successfully!")
        logger.error("Check server logs for initialization errors")
        raise HTTPException(
            status_code=500,
            detail="Database not initialized. Please restart the server and check logs for errors."
        )

    user = auth_db.get_session_user(token)

    if not user:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")

    return user


def require_role(allowed_roles: List[str]):
    """Decorator to require specific roles."""
    def role_checker(user: Dict[str, Any] = Depends(get_current_user)):
        if user['role'] not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail=f"Access denied. Required roles: {allowed_roles}"
            )
        return user
    return role_checker


# Role-based dependencies for different access levels
def get_moderator(user: Dict[str, Any] = Depends(get_current_user)):
    """Require moderator or higher role."""
    allowed = ['moderator', 'senior_moderator', 'content_analyst', 'policy_specialist', 'admin']
    if user['role'] not in allowed:
        raise HTTPException(status_code=403, detail="Moderator access required")
    return user


def get_senior_moderator(user: Dict[str, Any] = Depends(get_current_user)):
    """Require senior moderator or higher role."""
    allowed = ['senior_moderator', 'policy_specialist', 'admin']
    if user['role'] not in allowed:
        raise HTTPException(status_code=403, detail="Senior moderator access required")
    return user


def get_admin(user: Dict[str, Any] = Depends(get_current_user)):
    """Require admin role."""
    if user['role'] != 'admin':
        raise HTTPException(status_code=403, detail="Admin access required")
    return user
