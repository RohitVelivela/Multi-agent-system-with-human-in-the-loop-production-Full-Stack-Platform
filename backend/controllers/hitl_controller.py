from typing import Optional, Dict, List
from datetime import datetime
from fastapi import HTTPException

from models.content_models import HITLQueueItem, HITLReviewRequest
import dependencies
from agents.workflow import resume_from_hitl
from core.models import ContentStatus

async def get_hitl_review_queue(priority: Optional[str] = None, limit: int = 50):
    """Get the Human-in-the-Loop review queue."""
    try:
        # Build queue from pending reviews
        queue_items = []
        position = 1

        # Sort by priority (critical > high > medium > low)
        priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}

        sorted_reviews = sorted(
            dependencies.hitl_pending_reviews.items(),
            key=lambda x: (
                priority_order.get(x[1].get("hitl_priority", "low"), 4),
                x[1].get("hitl_waiting_since", "")
            )
        )

        for content_id, state in sorted_reviews:
            item_priority = state.get("hitl_priority", "low")

            # Apply priority filter if specified
            if priority and item_priority != priority:
                continue

            user_profile = state.get("user_profile")
            user_info = {}
            if user_profile:
                user_info = {
                    "username": user_profile.username,
                    "reputation": user_profile.reputation_score,
                    "account_age_days": user_profile.account_age_days,
                    "total_violations": user_profile.total_violations,
                    "verified": user_profile.verified
                }

            queue_items.append(HITLQueueItem(
                content_id=content_id,
                priority=item_priority,
                checkpoint=state.get("hitl_checkpoint", "unknown"),
                trigger_reasons=state.get("hitl_trigger_reasons", []),
                ai_recommendation=state.get("react_act_decision"),
                ai_confidence=state.get("react_confidence", 0.0),
                toxicity_score=state.get("toxicity_score", 0.0),
                violations=state.get("policy_violations", []),
                user_info=user_info,
                content_preview=state.get("content_text", "")[:200] + "...",
                waiting_since=state.get("hitl_waiting_since", ""),
                queue_position=position
            ))
            position += 1

            if position > limit:
                break

        return {
            "total_pending": len(dependencies.hitl_pending_reviews),
            "returned": len(queue_items),
            "queue": [item.dict() for item in queue_items]
        }

    except Exception as e:
        dependencies.logger.error(f"Error getting HITL queue: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def get_hitl_review_detail(content_id: str):
    """Get detailed information for a pending HITL review."""
    try:
        if content_id not in dependencies.hitl_pending_reviews:
            raise HTTPException(
                status_code=404,
                detail=f"Content {content_id} not found in HITL queue"
            )

        state = dependencies.hitl_pending_reviews[content_id]

        # Build comprehensive review packet
        user_profile = state.get("user_profile")

        review_packet = {
            "content_id": content_id,
            "status": "pending_human_review",

            # Content details
            "content": {
                "text": state.get("content_text", ""),
                "type": state.get("content_type", "unknown"),
                "platform": state.get("content_metadata").platform if state.get("content_metadata") else "unknown",
                "submitted_at": state.get("submission_timestamp", "")
            },

            # AI Analysis
            "ai_analysis": {
                "toxicity_score": state.get("toxicity_score", 0.0),
                "toxicity_level": state.get("toxicity_level", "unknown"),
                "sentiment": state.get("content_sentiment", "unknown"),
                "policy_violations": state.get("policy_violations", []),
                "violation_severity": state.get("violation_severity", "none"),
                "hate_speech_detected": state.get("hate_speech_detected", False),
                "harassment_detected": state.get("harassment_detected", False),
            },

            # ReAct Loop Results
            "react_analysis": {
                "decision": state.get("react_act_decision"),
                "confidence": state.get("react_confidence", 0.0),
                "reasoning": state.get("react_reasoning", ""),
                "think_output": state.get("react_think_output", ""),
            },

            # HITL Context
            "hitl_context": {
                "priority": state.get("hitl_priority", "unknown"),
                "checkpoint": state.get("hitl_checkpoint", "unknown"),
                "trigger_reasons": state.get("hitl_trigger_reasons", []),
                "waiting_since": state.get("hitl_waiting_since", ""),
            },

            # User Profile
            "user_profile": {
                "user_id": user_profile.user_id if user_profile else None,
                "username": user_profile.username if user_profile else None,
                "reputation_score": user_profile.reputation_score if user_profile else None,
                "reputation_tier": user_profile.reputation_tier if user_profile else None,
                "account_age_days": user_profile.account_age_days if user_profile else None,
                "total_posts": user_profile.total_posts if user_profile else None,
                "total_violations": user_profile.total_violations if user_profile else None,
                "previous_warnings": user_profile.previous_warnings if user_profile else None,
                "previous_suspensions": user_profile.previous_suspensions if user_profile else None,
                "verified": user_profile.verified if user_profile else False,
            },

            # Agent Decisions
            "agent_decisions": [
                {
                    "agent": dec.agent_name,
                    "decision": dec.decision.value if hasattr(dec.decision, 'value') else str(dec.decision),
                    "confidence": dec.confidence,
                    "flags": dec.flags,
                    "reasoning_preview": dec.reasoning[:300] + "..." if len(dec.reasoning) > 300 else dec.reasoning
                }
                for dec in state.get("agent_decisions", [])
            ],

            # Review options for human
            "review_options": {
                "available_decisions": [
                    {"value": "approve", "label": "Approve Content", "description": "Allow content to remain visible"},
                    {"value": "warn", "label": "Warn User", "description": "Issue a warning to the user"},
                    {"value": "remove", "label": "Remove Content", "description": "Remove the content from platform"},
                    {"value": "suspend_user", "label": "Suspend User", "description": "Temporarily suspend the user"},
                    {"value": "ban_user", "label": "Ban User", "description": "Permanently ban the user"},
                    {"value": "escalate", "label": "Escalate", "description": "Escalate to senior moderator"},
                ],
                "ai_recommendation": state.get("react_act_decision"),
                "requires_notes": True
            }
        }

        return review_packet

    except HTTPException:
        raise
    except Exception as e:
        dependencies.logger.error(f"Error getting HITL review details: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def process_hitl_decision(content_id: str, review: HITLReviewRequest):
    """Submit a human decision for pending HITL review."""
    try:
        if content_id not in dependencies.hitl_pending_reviews:
            raise HTTPException(
                status_code=404,
                detail=f"Content {content_id} not found in HITL queue"
            )

        # Validate decision
        valid_decisions = ["approve", "warn", "remove", "suspend_user", "ban_user", "escalate"]
        if review.decision.lower() not in valid_decisions:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid decision. Must be one of: {valid_decisions}"
            )

        start_time = datetime.now()

        # Get pending state
        pending_state = dependencies.hitl_pending_reviews[content_id]

        # Resume dependencies.workflow with human decision
        final_state = resume_from_hitl(
            graph=workflow,
            content_id=content_id,
            human_decision=review.decision.lower(),
            human_notes=review.notes,
            reviewer_name=review.reviewer_name,
            confidence_override=review.confidence_override,
            existing_state=pending_state
        )

        # Remove from pending queue
        del dependencies.hitl_pending_reviews[content_id]

        # Update database
        dependencies.db.update_content_status(
            content_id=content_id,
            status=final_state.get("status"),
            moderation_action=final_state.get("moderation_action"),
            action_reason=final_state.get("action_reason")
        )

        # Save the human review
        dependencies.db.save_manual_review(
            content_id=content_id,
            reviewer_name=review.reviewer_name,
            decision=review.decision,
            notes=review.notes
        )

        # Handle user actions if needed
        user_id = final_state.get("user_id")
        if final_state.get("user_suspended"):
            action_type = "ban" if review.decision == "ban_user" else "suspension"
            dependencies.db.record_user_action(
                user_id=user_id,
                action_type=action_type,
                reason=review.notes or "HITL review decision",
                content_id=content_id,
                duration_days=final_state.get("suspension_duration_days")
            )
        elif review.decision == "warn":
            dependencies.db.record_user_action(
                user_id=user_id,
                action_type="warning",
                reason=review.notes or "HITL review decision",
                content_id=content_id
            )

        # Update story/comment visibility if this is story content
        content_type = pending_state.get("content_type", "")
        is_approved = review.decision.lower() == "approve"
        new_status = final_state.get("status", "approved" if is_approved else "removed")

        if content_type == "story":
            story = dependencies.db.get_story_by_content_id(content_id)
            if story:
                dependencies.db.update_story_moderation(
                    story_id=story["story_id"],
                    moderation_status=new_status,
                    is_approved=is_approved,
                    is_visible=is_approved
                )
        elif content_type == "story_comment":
            comment = dependencies.db.get_comment_by_content_id(content_id)
            if comment:
                dependencies.db.update_comment_moderation(
                    comment_id=comment["comment_id"],
                    moderation_status=new_status,
                    is_approved=is_approved,
                    is_visible=is_approved
                )
        
        return {
            "success": True,
            "content_id": content_id,
            "decision": review.decision,
            "status": new_status,
            "processing_time": (datetime.now() - start_time).total_seconds()
        }

    except HTTPException:
        raise
    except Exception as e:
        dependencies.logger.error(f"Error processing HITL decision: {e}")
        raise HTTPException(status_code=500, detail=str(e))
