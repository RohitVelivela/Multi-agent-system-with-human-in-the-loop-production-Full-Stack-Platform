from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import random
from fastapi import HTTPException

from models.content_models import ContentSubmission, ContentResponse, ManualReviewRequest
import dependencies
from core.models import (
    ContentState, ContentStatus, UserProfile, ContentMetadata
)
from utils.tools import generate_content_id, generate_user_id
from agents.workflow import process_content

async def submit_new_content(submission: ContentSubmission) -> ContentResponse:
    """Submit content for moderation."""
    # Handle user_id/author_id and username flexibility
    user_id = submission.user_id or submission.author_id or generate_user_id()
    username = submission.username or f"user_{user_id[:8]}"

    dependencies.logger.info("\n" + "=" * 40)
    dependencies.logger.info("CONTENT SUBMISSION RECEIVED")
    dependencies.logger.info("=" * 40)
    dependencies.logger.info(f"   Content Text: {submission.content_text[:100]}...")
    dependencies.logger.info(f"   Username: {username}")
    dependencies.logger.info(f"   Content Type: {submission.content_type}")
    dependencies.logger.info(f"   Platform: {submission.platform}")

    try:
        start_time = datetime.now()
        dependencies.logger.info(f"\nStart Time: {start_time.isoformat()}")

        # Generate IDs
        content_id = generate_content_id()

        # Create user profile
        user_profile = UserProfile(
            user_id=user_id,
            username=username,
            account_age_days=submission.account_age_days,
            total_posts=submission.total_posts,
            total_violations=submission.total_violations,
            previous_warnings=submission.previous_warnings,
            previous_suspensions=submission.previous_suspensions,
            reputation_score=submission.reputation_score,
            reputation_tier="new_user",
            verified=submission.verified,
            follower_count=submission.follower_count
        )
        # Create content metadata
        metadata = ContentMetadata(
            content_id=content_id,
            content_type=submission.content_type,
            platform=submission.platform,
            created_at=datetime.now().isoformat(),
            language=submission.language
        )

        # Create initial state with ALL required fields
        initial_state: ContentState = {
            # Core identifiers
            "content_id": content_id,
            "submission_id": f"SUB-{content_id}",
            "submission_timestamp": datetime.now().isoformat(),

            # Content details
            "content_text": submission.content_text,
            "content_type": submission.content_type,
            "content_metadata": metadata,

            # Image/video analysis (for multimodal content)
            "image_urls": [],
            "video_urls": [],
            "image_descriptions": [],
            "detected_objects": [],
            "detected_text_in_media": [],

            # User information
            "user_profile": user_profile,
            "user_id": user_id,
            "username": username,

            # Content Analysis (populated by Content Analysis Agent)
            "content_category": None,
            "content_sentiment": None,
            "content_topics": [],
            "contains_sensitive_content": False,
            "explicit_content_detected": False,

            # Toxicity Detection (populated by Toxicity Detection Agent)
            "toxicity_score": None,
            "toxicity_level": None,
            "toxicity_categories": [],
            "hate_speech_detected": False,
            "harassment_detected": False,

            # Policy Violation (populated by Policy Violation Agent)
            "policy_violations": [],
            "violation_severity": None,
            "policy_flags": [],
            "recommended_action": None,

            # Reputation Scoring (populated by Reputation Agent)
            "user_reputation_score": None,
            "user_reputation_tier": None,
            "user_risk_score": None,
            "user_history_flags": [],
            "similar_violations_count": 0,

            # Appeal Information (for Appeal Review Agent)
            "is_appeal": False,
            "appeal_reason": None,
            "original_decision": None,
            "appeal_timestamp": None,

            # Action Enforcement (populated by Action Enforcement Agent)
            "moderation_action": None,
            "action_reason": "",
            "action_timestamp": None,
            "user_notified": False,
            "content_removed": False,
            "user_suspended": False,
            "suspension_duration_days": None,

            # Agent decisions tracking
            "agent_decisions": [],
            "current_agent": None,

            # Workflow control
            "status": ContentStatus.SUBMITTED.value,
            "requires_human_review": False,
            "human_review_reason": None,
            "overall_confidence": 0.0,

            # Manual review
            "reviewer_name": None,
            "review_notes": None,
            "review_decision": None,
            "review_timestamp": None,

            # Timestamps
            "created_at": datetime.now().isoformat(),
            "processed_at": None,

            # Memory/learning
            "similar_content": None,
            "historical_patterns": None,

            # ReAct Loop (Think-Act-Observe synthesis)
            "react_think_output": None,
            "react_act_decision": None,
            "react_observe_result": None,
            "react_confidence": None,
            "react_reasoning": None,

            # Human-in-the-Loop (HITL) fields
            "hitl_required": False,
            "hitl_trigger_reasons": [],
            "hitl_checkpoint": None,
            "hitl_priority": None,
            "hitl_assigned_to": None,
            "hitl_queue_position": None,
            "hitl_waiting_since": None,
            "hitl_human_decision": None,
            "hitl_human_notes": None,
            "hitl_human_confidence_override": None,
            "hitl_resolution_timestamp": None,
        }

        # Store in database
        dependencies.db.create_content_submission({
            "content_id": content_id,
            "submission_id": initial_state["submission_id"],
            "user_id": user_id,
            "username": username,
            "content_text": submission.content_text,
            "content_type": submission.content_type,
            "platform": submission.platform,
            "language": submission.language,
            "submission_timestamp": initial_state["submission_timestamp"],
            "status": ContentStatus.SUBMITTED.value,
            "toxicity_score": 0.0,
            "requires_human_review": False
        })

        # Create or update user
        dependencies.db.create_or_update_user({
            "user_id": user_id,
            "username": username,
            "account_age_days": submission.account_age_days,
            "total_posts": submission.total_posts,
            "total_violations": submission.total_violations,
            "previous_warnings": submission.previous_warnings,
            "previous_suspensions": submission.previous_suspensions,
            "reputation_score": submission.reputation_score,
            "reputation_tier": "new_user",
            "verified": submission.verified,
            "follower_count": submission.follower_count
        })

        # Process through workflow
        try:
            final_state = process_content(dependencies.workflow, initial_state)
        except Exception as workflow_error:
            dependencies.logger.error(f"\nWORKFLOW ERROR: {workflow_error}")
            import traceback
            traceback.print_exc()
            raise workflow_error

        # Update database with results
        dependencies.db.update_content_status(
            content_id=content_id,
            status=final_state.get("status"),
            moderation_action=final_state.get("moderation_action"),
            action_reason=final_state.get("action_reason"),
            toxicity_score=final_state.get("toxicity_score")
        )

        # Save agent decisions
        for decision in final_state.get("agent_decisions", []):
            dependencies.db.save_agent_decision(content_id, decision)

        # Save policy violations
        if final_state.get("policy_violations"):
            dependencies.db.save_policy_violations(
                content_id=content_id,
                violations=final_state.get("policy_violations", []),
                severity=final_state.get("violation_severity", "none"),
                agent_name="Policy Violation Agent"
            )

        # Update user reputation
        if final_state.get("user_reputation_score"):
            dependencies.db.update_user_reputation(
                user_id=user_id,
                new_score=final_state.get("user_reputation_score"),
                new_tier=final_state.get("user_reputation_tier", "new_user")
            )

        # Record user actions if needed
        if final_state.get("user_suspended"):
            action_type = "ban" if final_state.get("moderation_action") == "user_banned" else "suspension"
            dependencies.db.record_user_action(
                user_id=user_id,
                action_type=action_type,
                reason=final_state.get("action_reason", "Policy violation"),
                content_id=content_id,
                duration_days=final_state.get("suspension_duration_days")
            )
        elif final_state.get("moderation_action") == "warned":
            dependencies.db.record_user_action(
                user_id=user_id,
                action_type="warning",
                reason=final_state.get("action_reason", "Policy violation"),
                content_id=content_id
            )

        # Increment violations if content was removed
        if final_state.get("content_removed"):
            dependencies.db.increment_user_violations(user_id)

        # Check if HITL was triggered - store state for later resume
        hitl_required = final_state.get("hitl_required", False)
        if hitl_required and final_state.get("status") == ContentStatus.PENDING_HUMAN_REVIEW.value:
            # Store in pending reviews for later resume
            dependencies.hitl_pending_reviews[content_id] = final_state

        processing_time = (datetime.now() - start_time).total_seconds()

        return ContentResponse(
            content_id=content_id,
            status=final_state.get("status"),
            moderation_action=final_state.get("moderation_action"),
            action_reason=final_state.get("action_reason"),
            toxicity_score=final_state.get("toxicity_score") or 0.0,
            requires_human_review=final_state.get("requires_human_review", False),
            content_removed=final_state.get("content_removed", False),
            user_notified=final_state.get("user_notified", False),
            agent_decisions_count=len(final_state.get("agent_decisions", [])),
            processing_time=processing_time,
            # HITL fields
            hitl_required=hitl_required,
            hitl_priority=final_state.get("hitl_priority"),
            hitl_trigger_reasons=final_state.get("hitl_trigger_reasons", []),
            react_decision=final_state.get("react_act_decision"),
            react_confidence=final_state.get("react_confidence")
        )

    except Exception as e:
        dependencies.logger.error("\n" + "=" * 40)
        dependencies.logger.error("CONTENT SUBMISSION ERROR")
        dependencies.logger.error("=" * 40)
        dependencies.logger.error(f"   Error Type: {type(e).__name__}")
        dependencies.logger.error(f"   Error Message: {str(e)}")
        import traceback
        dependencies.logger.error(f"   Full Traceback:")
        traceback.print_exc()
        dependencies.logger.error("=" * 40 + "\n")
        raise HTTPException(status_code=500, detail=str(e))

async def get_pending_content_items(limit: int = 20):
    """Get content pending moderation or human review."""
    try:
        # Get content with pending statuses (including flagged which needs review)
        pending_statuses = ["submitted", "pending_human_review", "under_review", "analyzing", "flagged"]
        all_content = dependencies.db.get_all_content(limit=1000)

        pending_content = []
        for c in all_content:
            status = c.get("current_status") or c.get("status")
            if status in pending_statuses:
                # Ensure 'status' field exists for frontend compatibility
                c["status"] = status
                pending_content.append(c)
            if len(pending_content) >= limit:
                break

        return {
            "count": len(pending_content),
            "content": pending_content
        }

    except Exception as e:
        dependencies.logger.error(f"Error getting pending content: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def get_all_content_items(status: Optional[str] = None, limit: int = 100):
    """Get all content with optional status filter."""
    try:
        if status:
            content_list = dependencies.db.get_content_by_status(status, limit)
        else:
            content_list = dependencies.db.get_all_content(limit)

        # Ensure 'status' field exists for frontend compatibility
        for c in content_list:
            if "status" not in c and "current_status" in c:
                c["status"] = c["current_status"]

        return {
            "count": len(content_list),
            "content": content_list
        }

    except Exception as e:
        dependencies.logger.error(f"Error getting all content: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def get_content_details(content_id: str):
    """Get content details by ID."""
    try:
        content = dependencies.db.get_content_by_id(content_id)

        if not content:
            raise HTTPException(status_code=404, detail="Content not found")

        # Get agent decisions
        agent_decisions = dependencies.db.get_agent_executions(content_id)

        # Get policy violations for this content
        policy_violations = dependencies.db.get_policy_violations(content_id)

        # Transform agent_decisions from list to dict format expected by frontend
        agent_decisions_dict = {}
        for decision in agent_decisions:
            agent_name = decision.get("agent_name", "unknown")
            agent_decisions_dict[agent_name] = {
                "action": decision.get("decision", "unknown"),
                "confidence": decision.get("confidence_score", 0.0)
            }

        # Build response with field mappings for frontend compatibility
        return {
            # Map database fields to frontend expected fields
            "author_id": content.get("user_id"),
            "status": content.get("current_status"),
            "created_at": content.get("submission_timestamp") or content.get("created_at"),
            "platform": content.get("platform"),
            "content_text": content.get("content_text"),
            "content_type": content.get("content_type"),
            "requires_human_review": bool(content.get("requires_human_review")),
            # Analysis data
            "analysis": {
                "toxicity_score": content.get("toxicity_score", 0.0),
                "policy_violations": [v.get("violation_type") for v in policy_violations] if policy_violations else []
            },
            # Moderation result (if content has been moderated)
            "moderation_result": {
                "action": content.get("moderation_action"),
                "reasoning": content.get("action_reason"),
                "confidence": 0.85  # Default confidence for display
            } if content.get("moderation_action") else None,
            # Agent decisions in expected format
            "agent_decisions": agent_decisions_dict,
            # Include original content data for any other uses
            "content_id": content.get("content_id"),
            "user_id": content.get("user_id"),
            "username": content.get("username")
        }

    except HTTPException:
        raise
    except Exception as e:
        dependencies.logger.error(f"Error retrieving content: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def process_manual_review(content_id: str, reviewer_name: str, decision: str, notes: str):
    """Submit a manual review decision."""
    try:
        # Get content
        content = dependencies.db.get_content_by_id(content_id)

        if not content:
            raise HTTPException(status_code=404, detail="Content not found")

        # Save manual review
        dependencies.db.save_manual_review(
            content_id=content_id,
            reviewer_name=reviewer_name,
            decision=decision,
            notes=notes
        )

        # Update content status based on decision
        status_map = {
            "approve": ContentStatus.APPROVED.value,
            "remove": ContentStatus.REMOVED.value,
            "warn": ContentStatus.WARNED.value
        }
        new_status = status_map.get(decision)
        # Fallback if decision is not standard
        if not new_status:
             new_status = {
                "approve": ContentStatus.APPROVED.value,
                "remove": ContentStatus.REMOVED.value,
                "warn": ContentStatus.WARNED.value
            }.get(decision, content.get("current_status", "pending"))

        dependencies.db.update_content_status(
            content_id=content_id,
            status=new_status,
            moderation_action=decision,
            action_reason=notes
        )

        # Determine appeal outcome (compare original decision vs manual review decision)
        original_decision = content.get("moderation_action", "")
        appeal_outcome = "upheld"  # Default

        # If manual review differs from original AI decision, it's overturned
        if decision != original_decision:
            appeal_outcome = "overturned"

        # Update memory system with appeal outcome for learning
        try:
            from src.memory.memory import ModerationMemoryManager
            memory_mgr = ModerationMemoryManager()
            memory_mgr.update_decision_appeal_outcome(
                content_id=content_id,
                appeal_outcome=appeal_outcome
            )
        except Exception as mem_error:
            dependencies.logger.error(f"Could not update memory: {mem_error}")

        # Update story/comment visibility if this is story content
        content_type = content.get("content_type", "")
        is_approved = decision == "approve"

        if content_type == "story":
            # Find the story record
            story = dependencies.db.get_story_by_content_id(content_id)
            if story:
                # Update existing story
                dependencies.db.update_story_moderation(
                    story_id=story["story_id"],
                    moderation_status=new_status,
                    is_approved=is_approved,
                    is_visible=is_approved
                )
            elif is_approved:
                # Create story record if it doesn't exist and is being approved
                # Extract title from content_text (format: "[Title: XXX] YYY")
                content_text = content.get("content_text", "")
                title = "Untitled"
                story_content = content_text

                if content_text.startswith("[Title:"):
                    title_end = content_text.find("]")
                    if title_end > 0:
                        title = content_text[8:title_end].strip()
                        story_content = content_text[title_end+1:].strip()

                # Generate story_id
                timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
                story_id = f"STORY-{timestamp}-{random.randint(1000, 9999)}"

                dependencies.db.create_story({
                    "story_id": story_id,
                    "user_id": content.get("user_id", "unknown"),
                    "username": content.get("username", "unknown"),
                    "title": title,
                    "content_text": story_content,
                    "content_id": content_id,
                    "moderation_status": new_status,
                    "is_approved": is_approved,
                    "is_visible": is_approved,
                    "toxicity_score": content.get("toxicity_score", 0.0),
                    "created_at": content.get("submission_timestamp", datetime.now().isoformat())
                })

        elif content_type == "story_comment":
            # Find and update the comment record
            comment = dependencies.db.get_comment_by_content_id(content_id)
            if comment:
                dependencies.db.update_comment_moderation(
                    comment_id=comment["comment_id"],
                    moderation_status=new_status,
                    is_approved=is_approved,
                    is_visible=is_approved
                )
                if is_approved:
                    dependencies.db.increment_story_comments(comment["story_id"])

        return {
            "content_id": content_id,
            "review_decision": decision,
            "new_status": new_status,
            "reviewer": reviewer_name,
            "appeal_outcome": appeal_outcome,
            "message": f"Content {decision}d successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        dependencies.logger.error(f"Error processing manual review: {e}")
        raise HTTPException(status_code=500, detail=str(e))
