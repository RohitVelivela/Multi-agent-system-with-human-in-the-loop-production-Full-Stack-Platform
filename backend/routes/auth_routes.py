from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials

from models.auth_models import (
    LoginRequest, LoginResponse, RegisterRequest,
    PasswordUpdateRequest, UpdateUserRequest, UserResponse
)
from controllers import auth_controller
from dependencies import (
    get_current_user, get_admin, security
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

@router.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """Authenticate user and return session token."""
    return await auth_controller.login_user(request)

@router.get("/current-user")
async def get_current_user_info(user: Dict[str, Any] = Depends(get_current_user)):
    """Get current logged-in user information."""
    return {
        "user_id": user['user_id'],
        "username": user['username'],
        "full_name": user['full_name'],
        "role": user['role'],
        "email": user.get('email'),
        "phone": user.get('phone')
    }

@router.post("/logout")
async def logout(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Logout and invalidate session token."""
    token = credentials.credentials
    return await auth_controller.logout_user(token)

@router.post("/register")
async def register(request: RegisterRequest):
    """Register a new user account."""
    return await auth_controller.register_user(request)

@router.put("/password")
async def update_password(request: PasswordUpdateRequest, user: Dict = Depends(get_current_user)):
    """Update user password."""
    return await auth_controller.update_user_password(user['user_id'], user['username'], request)

@router.get("/users", dependencies=[Depends(get_admin)])
async def get_all_moderators():
    """Get all users (admin only)."""
    return await auth_controller.get_all_users_admin()

@router.get("/users/{user_id}", dependencies=[Depends(get_admin)])
async def get_user_by_id(user_id: int):
    """Get user details by ID (admin only)."""
    return await auth_controller.get_user_by_id_admin(user_id)

@router.post("/users/{user_id}/activate", dependencies=[Depends(get_admin)])
async def activate_user(user_id: int):
    """Activate a user account (admin only)."""
    return await auth_controller.set_user_active_status(user_id, True)

@router.post("/users/{user_id}/deactivate", dependencies=[Depends(get_admin)])
async def deactivate_user(user_id: int):
    """Deactivate a user account (admin only)."""
    return await auth_controller.set_user_active_status(user_id, False)

@router.put("/users/{user_id}", dependencies=[Depends(get_admin)])
async def update_user(user_id: int, request: UpdateUserRequest):
    """Update user information (admin only)."""
    return await auth_controller.update_user_details(user_id, request)

@router.delete("/users/{user_id}", dependencies=[Depends(get_admin)])
async def delete_user(user_id: int):
    """Delete a user (admin only)."""
    return await auth_controller.delete_user_account(user_id)

@router.get("/audit-log", dependencies=[Depends(get_admin)])
async def get_audit_log(user_id: Optional[int] = None, limit: int = 100):
    """Get audit log entries (admin only)."""
    return await auth_controller.get_audit_logs_admin(user_id, limit)

@router.get("/moderator-stats")
async def get_all_moderator_stats(user: Dict[str, Any] = Depends(get_current_user)):
    """Get performance statistics for all moderators."""
    return await auth_controller.get_moderator_statistics()

@router.get("/moderator-stats/{mod_user_id}")
async def get_moderator_stats_by_id(mod_user_id: int, user: Dict[str, Any] = Depends(get_current_user)):
    """Get performance statistics for a specific moderator."""
    if user['user_id'] != mod_user_id and user['role'] != 'admin':
        raise HTTPException(status_code=403, detail="Can only view own statistics")
    return await auth_controller.get_moderator_statistics(mod_user_id)
