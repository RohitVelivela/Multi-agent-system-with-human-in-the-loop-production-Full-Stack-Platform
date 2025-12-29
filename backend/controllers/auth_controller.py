from typing import Dict, Any, Optional, List
from fastapi import HTTPException
from models.auth_models import (
    LoginRequest, LoginResponse, RegisterRequest,
    PasswordUpdateRequest, UpdateUserRequest, UserResponse
)
import dependencies

async def login_user(request: LoginRequest) -> LoginResponse:
    """Authenticate user and return session token."""
    # Ensure dependencies.auth_db is initialized
    if dependencies.auth_db is None:
        raise HTTPException(status_code=500, detail="Database not initialized. Please restart the server.")

    user = dependencies.auth_db.authenticate_user(request.username, request.password)

    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    # Create session
    token = dependencies.auth_db.create_session(user['user_id'])

    # Log the login action
    dependencies.auth_db.log_action(user['user_id'], "login", details=f"User {user['username']} logged in")

    return LoginResponse(
        success=True,
        token=token,
        user={
            "user_id": user['user_id'],
            "username": user['username'],
            "full_name": user['full_name'],
            "role": user['role']
        }
    )

async def logout_user(token: str):
    """Logout and invalidate session token."""
    user = dependencies.auth_db.get_session_user(token)

    if user:
        dependencies.auth_db.log_action(user['user_id'], "logout", details=f"User {user['username']} logged out")

    dependencies.auth_db.delete_session(token)
    return {"success": True, "message": "Logged out successfully"}

async def register_user(request: RegisterRequest):
    """Register a new user account."""
    try:
        # Ensure dependencies.auth_db is initialized
        if dependencies.auth_db is None:
            raise HTTPException(status_code=500, detail="Database not initialized. Please restart the server.")

        # Create user with default 'user' role
        success = dependencies.auth_db.create_user(
            username=request.username,
            password=request.password,
            full_name=request.full_name,
            role='user',  # Default role for self-registration
            email=request.email,
            phone=request.phone
        )

        if not success:
            raise HTTPException(status_code=400, detail="Username already exists")

        return {
            "success": True,
            "message": "Registration successful! Please login with your credentials."
        }

    except HTTPException:
        raise
    except Exception as e:
        dependencies.logger.error(f"Error during registration: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def update_user_password(user_id: int, username: str, request: PasswordUpdateRequest):
    """Update user password."""
    try:
        # Verify current password
        authenticated_user = dependencies.auth_db.authenticate_user(username, request.current_password)

        if not authenticated_user:
            raise HTTPException(status_code=401, detail="Current password is incorrect")

        # Update password
        success = dependencies.auth_db.update_password(user_id, request.new_password)

        if not success:
            raise HTTPException(status_code=500, detail="Failed to update password")

        # Log the password change
        dependencies.auth_db.log_action(user_id, "password_change", details="User changed password")

        return {
            "success": True,
            "message": "Password updated successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        dependencies.logger.error(f"Error updating password: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def get_all_users_admin():
    """Get all users (admin only)."""
    users = dependencies.auth_db.get_all_users()
    return {
        "count": len(users),
        "users": users
    }

async def get_user_by_id_admin(user_id: int):
    """Get user details by ID (admin only)."""
    user = dependencies.auth_db.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

async def set_user_active_status(user_id: int, is_active: bool):
    """Activate/Deactivate a user account (admin only)."""
    dependencies.auth_db.update_user_active_status(user_id, is_active)
    action = "activated" if is_active else "deactivated"
    return {"success": True, "message": f"User {user_id} {action}"}

async def update_user_details(user_id: int, request: UpdateUserRequest):
    """Update user information (admin only)."""
    try:
        # Check if user exists
        user = dependencies.auth_db.get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Update user
        success = dependencies.auth_db.update_user(
            user_id=user_id,
            full_name=request.full_name,
            role=request.role,
            email=request.email,
            phone=request.phone,
            is_active=request.is_active
        )

        if not success:
            raise HTTPException(status_code=500, detail="Failed to update user")

        return {
            "success": True,
            "message": f"User {user_id} updated successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        dependencies.logger.error(f"Error updating user: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def delete_user_account(user_id: int):
    """Delete a user (admin only)."""
    try:
        # Check if user exists
        user = dependencies.auth_db.get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Delete user
        success = dependencies.auth_db.delete_user(user_id)

        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete user")

        return {
            "success": True,
            "message": f"User {user_id} deleted successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        dependencies.logger.error(f"Error deleting user: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def get_audit_logs_admin(user_id: Optional[int] = None, limit: int = 100):
    """Get audit log entries (admin only)."""
    logs = dependencies.auth_db.get_audit_log(user_id=user_id, limit=limit)
    return {
        "count": len(logs),
        "logs": logs
    }

async def get_moderator_statistics(mod_user_id: Optional[int] = None):
    """Get performance statistics for moderators."""
    if mod_user_id:
        stats = dependencies.auth_db.get_moderator_stats(mod_user_id)
        if not stats:
            raise HTTPException(status_code=404, detail="Moderator stats not found")
        return stats
    else:
        stats = dependencies.auth_db.get_all_moderator_stats()
        return {
            "count": len(stats),
            "moderators": stats
        }
