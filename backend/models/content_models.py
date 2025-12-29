from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class ContentSubmission(BaseModel):
    """Content submission request."""
    content_text: str = Field(..., description="Content text to moderate")
    content_type: str = Field("text", description="Type of content (text, image, video, comment, post)")
    user_id: Optional[str] = Field(None, description="User ID (will be generated if not provided)")
    author_id: Optional[str] = Field(None, description="Author ID (alternative to user_id)")
    username: Optional[str] = Field(None, description="Username (optional)")
    platform: str = Field("forum", description="Platform name (forum, comment, post, message, etc.)")
    language: str = Field("en", description="Content language code")

    # User profile information
    account_age_days: int = Field(30, description="User account age in days")
    total_posts: int = Field(0, description="Total posts by user")
    total_violations: int = Field(0, description="Previous violations")
    previous_warnings: int = Field(0, description="Previous warnings")
    previous_suspensions: int = Field(0, description="Previous suspensions")
    reputation_score: float = Field(0.7, description="User reputation score (0-1)")
    verified: bool = Field(False, description="Is user verified")
    follower_count: int = Field(0, description="Number of followers")


class AppealSubmission(BaseModel):
    """Appeal submission request."""
    content_id: str = Field(..., description="Content ID being appealed")
    user_id: str = Field(..., description="User ID submitting appeal")
    appeal_reason: str = Field(..., description="Reason for appeal")


class ManualReviewRequest(BaseModel):
    """Manual review request."""
    content_id: str = Field(..., description="Content ID to review")
    reviewer_name: str = Field(..., description="Name of reviewer")
    decision: str = Field(..., description="Review decision (approve, remove, warn)")
    notes: str = Field("", description="Review notes")


class HITLReviewRequest(BaseModel):
    """Human-in-the-Loop review request."""
    decision: str = Field(..., description="Human decision (approve, warn, remove, suspend_user, ban_user, escalate)")
    reviewer_name: str = Field(..., description="Name of the human reviewer")
    notes: str = Field("", description="Review notes and reasoning")
    confidence_override: Optional[float] = Field(None, description="Override confidence (0-1), defaults to 1.0")


class HITLQueueItem(BaseModel):
    """Item in the HITL review queue."""
    content_id: str
    priority: str
    checkpoint: str
    trigger_reasons: List[str]
    ai_recommendation: Optional[str]
    ai_confidence: float
    toxicity_score: float
    violations: List[str]
    user_info: Dict[str, Any]
    content_preview: str
    waiting_since: str
    queue_position: int


class ContentResponse(BaseModel):
    """Content moderation response."""
    content_id: str
    status: str
    moderation_action: Optional[str]
    action_reason: Optional[str]
    toxicity_score: float
    requires_human_review: bool
    content_removed: bool
    user_notified: bool
    agent_decisions_count: int
    processing_time: float
    # HITL-specific fields
    hitl_required: bool = False
    hitl_priority: Optional[str] = None
    hitl_trigger_reasons: List[str] = []
    react_decision: Optional[str] = None
    react_confidence: Optional[float] = None
