from typing import Optional, Dict
from fastapi import APIRouter, Depends, BackgroundTasks

from models.content_models import ContentSubmission, ContentResponse, ManualReviewRequest
from controllers import content_controller
from dependencies import get_current_user

router = APIRouter(prefix="/api/content", tags=["Content"])

@router.post("/submit", response_model=ContentResponse)
async def submit_content(submission: ContentSubmission, background_tasks: BackgroundTasks):
    """Submit content for moderation."""
    # Note: background_tasks is currently unused in the logic but kept for interface compatibility
    return await content_controller.submit_new_content(submission)

@router.get("/pending")
async def get_pending_content(limit: int = 20):
    """Get content pending moderation or human review."""
    return await content_controller.get_pending_content_items(limit)

@router.get("/all")
async def get_all_content_endpoint(status: Optional[str] = None, limit: int = 100):
    """Get all content with optional status filter."""
    return await content_controller.get_all_content_items(status, limit)

@router.get("")
async def list_content(status: Optional[str] = None, limit: int = 100):
    """List content submissions."""
    return await content_controller.get_all_content_items(status, limit)

@router.get("/{content_id}")
async def get_content(content_id: str):
    """Get content details by ID."""
    return await content_controller.get_content_details(content_id)

@router.post("/review")
async def manual_review(review: ManualReviewRequest):
    """Submit a manual review decision."""
    return await content_controller.process_manual_review(
        review.content_id, 
        review.reviewer_name, 
        review.decision, 
        review.notes
    )

@router.post("/{content_id}/manual-review")
async def manual_review_by_id(content_id: str, review: dict):
    """Submit a manual review decision for specific content."""
    reviewer_name = review.get("reviewer_name", "Moderator")
    decision = review.get("decision")
    notes = review.get("notes", "")
    return await content_controller.process_manual_review(
        content_id, reviewer_name, decision, notes
    )
