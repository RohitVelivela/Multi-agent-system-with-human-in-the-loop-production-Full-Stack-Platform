from typing import Optional
from fastapi import APIRouter

from models.content_models import AppealSubmission
from controllers import appeal_controller

router = APIRouter(prefix="/api/appeals", tags=["Appeals"])

@router.post("/submit")
async def submit_appeal(appeal: AppealSubmission):
    """Submit an appeal for moderation decision."""
    return await appeal_controller.submit_new_appeal(appeal)

@router.get("/pending")
async def get_pending_appeals(limit: int = 20):
    """Get pending appeals awaiting review."""
    return await appeal_controller.get_appeals_pending(limit)

@router.get("/all")
async def get_all_appeals_endpoint(status: Optional[str] = None, limit: int = 100):
    """Get all appeals with optional status filter."""
    return await appeal_controller.get_all_appeals(status, limit)

@router.get("/content/{content_id}")
async def get_appeals_by_content(content_id: str):
    """Get all appeals for a specific content item."""
    return await appeal_controller.get_appeals_by_content_id(content_id)

@router.get("/{appeal_id}")
async def get_appeal_by_id(appeal_id: str):
    """Get appeal details by ID."""
    return await appeal_controller.get_appeal_details(appeal_id)

@router.get("/user/{user_id}")
async def get_user_appeals(user_id: str):
    """Get all appeals submitted by a specific user."""
    return await appeal_controller.get_appeals_by_user(user_id)

@router.post("/{appeal_id}/review")
async def review_appeal(appeal_id: str, review_data: dict):
    """Review and decide on an appeal."""
    return await appeal_controller.review_appeal_decision(appeal_id, review_data)
