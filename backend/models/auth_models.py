from typing import Dict, Any, Optional
from pydantic import BaseModel, Field

class LoginRequest(BaseModel):
    """Login request."""
    username: str = Field(..., description="Username")
    password: str = Field(..., description="Password")


class LoginResponse(BaseModel):
    """Login response."""
    success: bool
    token: str
    user: Dict[str, Any]


class UserResponse(BaseModel):
    """User information response."""
    user_id: int
    username: str
    full_name: str
    role: str
    email: Optional[str] = None
    phone: Optional[str] = None


class RegisterRequest(BaseModel):
    """User registration request."""
    username: str = Field(..., min_length=3, max_length=50, description="Username (3-50 characters)")
    password: str = Field(..., min_length=6, description="Password (minimum 6 characters)")
    full_name: str = Field(..., min_length=2, max_length=100, description="Full name")
    email: Optional[str] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, description="Phone number")


class PasswordUpdateRequest(BaseModel):
    """Password update request."""
    current_password: str = Field(..., description="Current password")
    new_password: str = Field(..., min_length=6, description="New password (minimum 6 characters)")


class UpdateUserRequest(BaseModel):
    """Update user request (admin only)."""
    full_name: Optional[str] = Field(None, min_length=2, max_length=100)
    role: Optional[str] = Field(None, description="User role")
    email: Optional[str] = None
    phone: Optional[str] = None
    is_active: Optional[bool] = None
