from typing import Optional
from fastapi import APIRouter

from models.content_models import HITLReviewRequest
from controllers import hitl_controller

router = APIRouter(prefix="/api/hitl", tags=["Human-in-the-Loop"])

@router.get("/queue")
async def get_hitl_queue(priority: Optional[str] = None, limit: int = 50):
    """
    Get the Human-in-the-Loop review queue.
    Returns content pending human review, sorted by priority.
    """
    return await hitl_controller.get_hitl_review_queue(priority, limit)

@router.get("/review/{content_id}")
async def get_hitl_review_details(content_id: str):
    """
    Get detailed information for a pending HITL review.
    Returns full content, AI analysis, and review prompt for human moderator.
    """
    return await hitl_controller.get_hitl_review_detail(content_id)

@router.post("/review/{content_id}")
async def submit_hitl_review(content_id: str, review: HITLReviewRequest):
    """
    Submit a human decision for pending HITL review.
    This resumes the paused workflow with the human's decision.
    """
    return await hitl_controller.process_hitl_decision(content_id, review)
