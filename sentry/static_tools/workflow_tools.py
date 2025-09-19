"""
Workflow pattern discovery and guidance tools for Project Sentry.
Helps agents understand and follow proper API workflow sequences.
"""

import logging
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field
from sentry.core.workflow_patterns import workflow_learner
from sentry.core.state import StateStore

logger = logging.getLogger(__name__)


class GetWorkflowSuggestionsParams(BaseModel):
    """Parameters for getting workflow suggestions."""
    session_id: str = Field(..., description="Session ID to analyze current workflow state")
    current_tool: Optional[str] = Field(default=None, description="Current tool being considered")


def get_workflow_suggestions(params: GetWorkflowSuggestionsParams) -> Dict[str, Any]:
    """
    Get workflow suggestions based on current session state and learned patterns.
    
    This tool analyzes the current workflow sequence in your session and suggests
    the next logical steps based on previously successful patterns.
    
    Args:
        session_id: Your current session ID
        current_tool: Optional tool you're considering using next
        
    Returns:
        Dict containing workflow suggestions, next steps, and confidence scores.
    """
    try:
        state_store = StateStore()
        
        # Get current workflow sequence from session
        current_sequence = state_store.get_value(params.session_id, "_workflow_sequence") or []
        
        # Get next step suggestions from learned patterns
        suggestions = workflow_learner.get_next_step_suggestions(current_sequence)
        
        result = {
            "success": True,
            "current_sequence": current_sequence,
            "suggestions": suggestions,
            "session_id": params.session_id
        }
        
        # If a specific tool is being considered, check if it's a good next step
        if params.current_tool:
            is_suggested = any(s["next_step"] == params.current_tool for s in suggestions)
            result["tool_analysis"] = {
                "tool": params.current_tool,
                "is_suggested": is_suggested,
                "confidence": next((s["confidence"] for s in suggestions if s["next_step"] == params.current_tool), 0.0)
            }
        
        logger.info(f"Generated {len(suggestions)} workflow suggestions for session {params.session_id}")
        return result
        
    except Exception as e:
        logger.error(f"Failed to get workflow suggestions: {e}")
        return {
            "success": False,
            "error": str(e),
            "session_id": params.session_id
        }


class AnalyzeWorkflowErrorParams(BaseModel):
    """Parameters for analyzing workflow errors."""
    session_id: str = Field(..., description="Session ID where the error occurred")
    error_response: Dict[str, Any] = Field(..., description="The error response from a failed API call")
    failed_tool: str = Field(..., description="Name of the tool that failed")


def analyze_workflow_error(params: AnalyzeWorkflowErrorParams) -> Dict[str, Any]:
    """
    Analyze a workflow error and provide enhanced suggestions.
    
    This tool takes an API error and analyzes it for workflow dependency issues,
    providing specific suggestions based on enterprise error patterns and learned workflows.
    
    Args:
        session_id: Session where the error occurred
        error_response: The error response from the failed API call
        failed_tool: Name of the tool that failed
        
    Returns:
        Enhanced error analysis with workflow suggestions and remediation steps.
    """
    try:
        state_store = StateStore()
        
        # Get current workflow sequence
        previous_tools = state_store.get_value(params.session_id, "_workflow_sequence") or []
        
        # Use workflow learner to enhance the error
        enhanced_error = workflow_learner.record_failure(
            attempted_tool=params.failed_tool,
            previous_tools=previous_tools,
            error_response=params.error_response
        )
        
        # Add additional context
        result = {
            "success": True,
            "original_error": params.error_response,
            "enhanced_analysis": enhanced_error,
            "current_sequence": previous_tools,
            "failed_tool": params.failed_tool,
            "session_id": params.session_id
        }
        
        # If workflow suggestions were added, highlight them
        if "workflow_suggestion" in enhanced_error:
            result["key_insights"] = {
                "has_workflow_suggestions": True,
                "suggested_prerequisite": enhanced_error["workflow_suggestion"].get("suggested_prerequisite"),
                "suggested_action": enhanced_error["workflow_suggestion"].get("suggested_action"),
                "confidence": enhanced_error["workflow_suggestion"].get("confidence", 0.0)
            }
        
        logger.info(f"Analyzed workflow error for tool {params.failed_tool} in session {params.session_id}")
        return result
        
    except Exception as e:
        logger.error(f"Failed to analyze workflow error: {e}")
        return {
            "success": False,
            "error": str(e),
            "session_id": params.session_id,
            "failed_tool": params.failed_tool
        }


class GetLearnedPatternsParams(BaseModel):
    """Parameters for getting learned workflow patterns."""
    pattern_filter: Optional[str] = Field(default=None, description="Optional filter for specific tool or pattern")
    min_confidence: Optional[float] = Field(default=0.5, description="Minimum confidence threshold (0.0-1.0)")


def get_learned_patterns(params: GetLearnedPatternsParams) -> Dict[str, Any]:
    """
    Get learned workflow patterns from the system's knowledge base.
    
    This tool provides access to the workflow patterns that have been learned
    from actual API execution results, including success rates and confidence scores.
    
    Args:
        pattern_filter: Optional filter to search for specific tools or patterns
        min_confidence: Minimum confidence threshold for returned patterns
        
    Returns:
        Dict containing learned patterns, success rates, and usage statistics.
    """
    try:
        patterns = workflow_learner.patterns
        filtered_patterns = []
        
        for pattern_key, pattern in patterns.items():
            # Calculate confidence based on success rate
            total_attempts = pattern.success_count + pattern.failure_count
            confidence = pattern.success_count / total_attempts if total_attempts > 0 else 0.0
            
            # Apply filters
            if params.min_confidence and confidence < params.min_confidence:
                continue
                
            if params.pattern_filter and params.pattern_filter.lower() not in pattern_key.lower():
                continue
            
            filtered_patterns.append({
                "pattern": pattern_key,
                "sequence": pattern.sequence,
                "success_count": pattern.success_count,
                "failure_count": pattern.failure_count,
                "confidence": confidence,
                "last_seen": pattern.last_seen,
                "context": pattern.context
            })
        
        # Sort by confidence and success count
        filtered_patterns.sort(key=lambda x: (x["confidence"], x["success_count"]), reverse=True)
        
        result = {
            "success": True,
            "patterns": filtered_patterns,
            "total_patterns": len(patterns),
            "filtered_count": len(filtered_patterns),
            "filters_applied": {
                "pattern_filter": params.pattern_filter,
                "min_confidence": params.min_confidence
            }
        }
        
        logger.info(f"Retrieved {len(filtered_patterns)} learned patterns (filtered from {len(patterns)} total)")
        return result
        
    except Exception as e:
        logger.error(f"Failed to get learned patterns: {e}")
        return {
            "success": False,
            "error": str(e)
        }


class ResetWorkflowSequenceParams(BaseModel):
    """Parameters for resetting workflow sequence."""
    session_id: str = Field(..., description="Session ID to reset")


def reset_workflow_sequence(params: ResetWorkflowSequenceParams) -> Dict[str, Any]:
    """
    Reset the workflow sequence for a session.
    
    This tool clears the current workflow sequence tracking for a session,
    useful when starting a new test scenario or when workflow tracking gets out of sync.
    
    Args:
        session_id: Session ID to reset
        
    Returns:
        Confirmation of reset operation.
    """
    try:
        state_store = StateStore()
        
        # Get current sequence before clearing
        current_sequence = state_store.get_value(params.session_id, "_workflow_sequence") or []
        
        # Clear the workflow sequence
        state_store.set_value(params.session_id, "_workflow_sequence", [])
        
        result = {
            "success": True,
            "message": "Workflow sequence reset successfully",
            "previous_sequence": current_sequence,
            "session_id": params.session_id
        }
        
        logger.info(f"Reset workflow sequence for session {params.session_id}")
        return result
        
    except Exception as e:
        logger.error(f"Failed to reset workflow sequence: {e}")
        return {
            "success": False,
            "error": str(e),
            "session_id": params.session_id
        }
