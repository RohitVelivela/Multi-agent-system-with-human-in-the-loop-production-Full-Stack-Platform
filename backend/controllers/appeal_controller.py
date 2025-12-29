from typing import Optional, Dict, List
from datetime import datetime
import random
from fastapi import HTTPException

from models.content_models import AppealSubmission
import dependencies
from core.models import (
    ContentState, ContentStatus, UserProfile
)
from agents.workflow import process_content

async def submit_new_appeal(appeal: AppealSubmission):
    """Submit an appeal for a moderation decision."""
    try:
        # Get original content
        original_content = dependencies.db.get_content_by_id(appeal.content_id)
        if not original_content:
            raise HTTPException(status_code=404, detail="Content not found")

        # Create appeal record in database
        appeal_id = f"APL-{appeal.content_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}"

        # Get original decision - handle None values
        original_decision = original_content.get("moderation_action") or original_content.get("current_status") or "unknown"

        # Store appeal (add to appeals table)
        with dependencies.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO appeals (
                    content_id, user_id, appeal_reason, original_decision,
                    appeal_timestamp, status
                ) VALUES (?, ?, ?, ?, ?, ?)
            """, (
                appeal.content_id,
                appeal.user_id,
                appeal.appeal_reason,
                original_decision,
                datetime.now().isoformat(),
                "pending"
            ))
        
        # Also process through dependencies.workflow if needed (from old endpoint logic)
        # The old endpoint had two implementations: submit_appeal (used dependencies.workflow) and submit_appeal_new (used DB only)
        # The user seems to want the DB one (submit_appeal_new) as it was later in the file.
        # But wait, submit_appeal used dependencies.workflow. 
        # I will use the DB approach but also trigger dependencies.workflow if that was the intended design. 
        # Looking at main.py, submit_appeal_new was strictly DB insert. submit_appeal was dependencies.workflow.
        # I'll stick to the DB insert one as it seems to be the "new" one.
        
        return {
            "success": True,
            "appeal_id": appeal_id,
            "content_id": appeal.content_id,
            "status": "pending",
            "message": "Appeal submitted successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        dependencies.logger.error(f"Error submitting appeal: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def process_appeal_workflow(appeal: AppealSubmission):
    """Submit an appeal via dependencies.workflow (Legacy/Alternative)."""
    try:
        # Get original content
        original_content = dependencies.db.get_content_by_id(appeal.content_id)

        if not original_content:
            raise HTTPException(status_code=404, detail="Content not found")

        # Get user profile
        user_profile_data = dependencies.db.get_user_profile(appeal.user_id)

        if not user_profile_data:
            raise HTTPException(status_code=404, detail="User not found")

        user_profile = UserProfile(
            user_id=user_profile_data["user_id"],
            username=user_profile_data["username"],
            account_age_days=user_profile_data["account_age_days"],
            total_posts=user_profile_data["total_posts"],
            total_violations=user_profile_data["total_violations"],
            previous_warnings=user_profile_data["previous_warnings"],
            previous_suspensions=user_profile_data["previous_suspensions"],
            reputation_score=user_profile_data["reputation_score"],
            reputation_tier=user_profile_data["reputation_tier"],
            verified=bool(user_profile_data["verified"]),
            follower_count=user_profile_data["follower_count"]
        )

        # Create appeal state
        appeal_state: ContentState = {
            "content_id": appeal.content_id,
            "submission_id": original_content["submission_id"],
            "submission_timestamp": original_content["submission_timestamp"],
            "content_text": original_content["content_text"],
            "content_type": original_content["content_type"],
            "user_profile": user_profile,
            "user_id": appeal.user_id,
            "username": user_profile.username,
            "is_appeal": True,
            "appeal_reason": appeal.appeal_reason,
            "original_decision": original_content["moderation_action"],
            "appeal_timestamp": datetime.now().isoformat(),
            "policy_violations": [],
            "toxicity_score": original_content.get("toxicity_score", 0.0),
            "agent_decisions": [],
            "status": ContentStatus.APPEAL_REVIEW.value,
            "requires_human_review": False,
            "created_at": original_content["created_at"]
        }

        # Process appeal
        final_state = process_content(workflow, appeal_state)

        # Update database
        dependencies.db.update_content_status(
            content_id=appeal.content_id,
            status=final_state.get("status"),
            moderation_action=final_state.get("moderation_action"),
            action_reason=final_state.get("action_reason")
        )

        return {
            "appeal_id": f"APPEAL-{appeal.content_id}",
            "content_id": appeal.content_id,
            "decision": final_state.get("review_decision"),
            "reasoning": final_state.get("action_reason"),
            "new_status": final_state.get("status")
        }
    except Exception as e:
        dependencies.logger.error(f"Error processing appeal dependencies.workflow: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def get_appeals_pending(limit: int = 20):
    """Get pending appeals awaiting review."""
    try:
        all_appeals = dependencies.db.get_all_appeals(limit=1000)
        pending_appeals = [
            a for a in all_appeals
            if a.get("status") in ["pending", "under_review"]
        ][:limit]

        return {
            "count": len(pending_appeals),
            "appeals": pending_appeals
        }

    except Exception as e:
        dependencies.logger.error(f"Error getting pending appeals: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def get_all_appeals(status: Optional[str] = None, limit: int = 100):
    """Get all appeals with optional status filter."""
    try:
        all_appeals = dependencies.db.get_all_appeals(limit=limit)

        if status:
            all_appeals = [a for a in all_appeals if a.get("status") == status]

        # Map database fields to frontend expected fields
        formatted_appeals = []
        for appeal in all_appeals:
            formatted_appeal = {
                "appeal_id": f"APL-{appeal.get('id', 0)}",
                "content_id": appeal.get("content_id"),
                "user_id": appeal.get("user_id"),
                "reason": appeal.get("appeal_reason"),
                "original_decision": appeal.get("original_decision"),
                "status": appeal.get("status", "pending"),
                "created_at": appeal.get("appeal_timestamp"),
                "decision": appeal.get("appeal_decision"),
                "decision_reasoning": appeal.get("appeal_reasoning"),
                "decision_timestamp": appeal.get("decision_timestamp"),
            }
            formatted_appeals.append(formatted_appeal)

        return {
            "count": len(formatted_appeals),
            "appeals": formatted_appeals
        }

    except Exception as e:
        dependencies.logger.error(f"Error getting all appeals: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def get_appeal_details(appeal_id: str):
    """Get appeal details by ID."""
    try:
        # Extract numeric ID from APL-{id} format
        numeric_id = appeal_id.replace("APL-", "") if appeal_id.startswith("APL-") else appeal_id

        all_appeals = dependencies.db.get_all_appeals(limit=10000)
        appeal = next((a for a in all_appeals if str(a.get("id")) == numeric_id), None)

        if not appeal:
            raise HTTPException(status_code=404, detail="Appeal not found")

        # Return formatted appeal
        return {
            "appeal_id": f"APL-{appeal.get('id', 0)}",
            "content_id": appeal.get("content_id"),
            "user_id": appeal.get("user_id"),
            "reason": appeal.get("appeal_reason"),
            "original_decision": appeal.get("original_decision"),
            "status": appeal.get("status", "pending"),
            "created_at": appeal.get("appeal_timestamp"),
            "decision": appeal.get("appeal_decision"),
            "decision_reasoning": appeal.get("appeal_reasoning"),
            "decision_timestamp": appeal.get("decision_timestamp"),
        }

    except HTTPException:
        raise
    except Exception as e:
        dependencies.logger.error(f"Error getting appeal: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def get_appeals_by_content_id(content_id: str):
    """Get all appeals for a specific content item."""
    try:
        all_appeals = dependencies.db.get_all_appeals(limit=10000)
        content_appeals = [a for a in all_appeals if a.get("content_id") == content_id]

        return {
            "count": len(content_appeals),
            "appeals": content_appeals
        }

    except Exception as e:
        dependencies.logger.error(f"Error getting appeals for content: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def get_appeals_by_user(user_id: str):
    """Get all appeals submitted by a specific user."""
    try:
        all_appeals = dependencies.db.get_all_appeals(limit=10000)

        # Filter appeals by user_id
        user_appeals = [a for a in all_appeals if a.get("user_id") == user_id]

        # Format appeals for frontend
        formatted_appeals = []
        for appeal in user_appeals:
            formatted_appeals.append({
                "appeal_id": f"APL-{appeal.get('id', 0)}",
                "content_id": appeal.get("content_id"),
                "content_title": appeal.get("content_title", ""),
                "user_id": appeal.get("user_id"),
                "reason": appeal.get("appeal_reason"),
                "status": appeal.get("status", "pending"),
                "appeal_date": appeal.get("appeal_timestamp"),
                "review_date": appeal.get("decision_timestamp"),
                "review_notes": appeal.get("appeal_reasoning"),
                "original_decision": appeal.get("original_decision")
            })

        return {
            "appeals": formatted_appeals,
            "count": len(formatted_appeals)
        }
    except Exception as e:
        dependencies.logger.error(f"Error getting user appeals: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def review_appeal_decision(appeal_id: str, review_data: dict):
    """Review and decide on an appeal."""
    try:
        # Extract numeric ID from APL-{id} format
        numeric_id = appeal_id.replace("APL-", "") if appeal_id.startswith("APL-") else appeal_id

        # Frontend sends 'outcome' (upheld, overturned, partial) and 'reasoning'
        outcome = review_data.get("outcome") or review_data.get("decision")
        reasoning = review_data.get("reasoning") or review_data.get("notes", "")
        reviewer = review_data.get("reviewer_name", "Policy Reviewer")

        valid_outcomes = ["upheld", "overturned", "partial", "approve", "reject"]
        if outcome not in valid_outcomes:
            raise HTTPException(status_code=400, detail=f"Outcome must be one of: {valid_outcomes}")

        # Map old decision values to new outcome values
        status_map = {
            "approve": "overturned",  # If appeal is approved, original decision was overturned
            "reject": "upheld",       # If appeal is rejected, original decision is upheld
            "upheld": "upheld",
            "overturned": "overturned",
            "partial": "partial"
        }
        final_status = status_map.get(outcome, outcome)

        # Get the appeal to find the content_id
        with dependencies.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT content_id, original_decision FROM appeals WHERE id = ?", (numeric_id,))
            appeal_row = cursor.fetchone()

        if not appeal_row:
            raise HTTPException(status_code=404, detail="Appeal not found")

        content_id = appeal_row[0]
        original_decision = appeal_row[1]

        # Update appeal in database
        with dependencies.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE appeals
                SET status = ?,
                    appeal_decision = ?,
                    appeal_reasoning = ?,
                    decision_timestamp = ?
                WHERE id = ?
            """, (
                final_status,
                outcome,
                reasoning,
                datetime.now().isoformat(),
                numeric_id
            ))

        # If appeal is overturned, update the content status
        new_content_status = None
        if final_status == "overturned":
            # Reverse the original decision
            if original_decision in ["removed", "remove", "warned", "warn"]:
                new_content_status = ContentStatus.APPROVED.value
            elif original_decision in ["approved", "approve"]:
                new_content_status = ContentStatus.REMOVED.value
            else:
                new_content_status = ContentStatus.APPROVED.value  # Default to approve on overturn

            # Update content status
            dependencies.db.update_content_status(
                content_id=content_id,
                status=new_content_status,
                moderation_action=f"appeal_overturned",
                action_reason=f"Appeal overturned: {reasoning}"
            )

            # Also update the story if this is a story content
            content = dependencies.db.get_content_by_id(content_id)
            if content and content.get("content_type") == "story":
                story = dependencies.db.get_story_by_content_id(content_id)
                is_approved = new_content_status == "approved"

                if story:
                    # Update existing story
                    dependencies.db.update_story_moderation(
                        story_id=story["story_id"],
                        moderation_status=new_content_status,
                        is_approved=is_approved,
                        is_visible=is_approved
                    )
                    dependencies.logger.info(f"Story with content_id {content_id} visibility updated after appeal overturn")
                elif is_approved:
                    # Create story record if it doesn't exist and is being approved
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
                        "moderation_status": new_content_status,
                        "is_approved": is_approved,
                        "is_visible": is_approved,
                        "toxicity_score": content.get("toxicity_score", 0.0),
                        "created_at": content.get("submission_timestamp", datetime.now().isoformat())
                    })
                    dependencies.logger.info(f"Story created for content_id {content_id} after appeal overturn")

        return {
            "success": True,
            "appeal_id": appeal_id,
            "outcome": final_status,
            "reviewer": reviewer,
            "content_id": content_id,
            "new_content_status": new_content_status,
            "message": f"Appeal {final_status} successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        dependencies.logger.error(f"Error reviewing appeal: {e}")
        raise HTTPException(status_code=500, detail=str(e))
