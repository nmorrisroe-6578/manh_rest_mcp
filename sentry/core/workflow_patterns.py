"""
Workflow pattern learning and enterprise error parsing for Project Sentry.
Learns from actual API results to build workflow dependency knowledge.
"""

import json
import re
import logging
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass, asdict
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class WorkflowPattern:
    """Represents a learned workflow pattern."""
    sequence: List[str]  # List of API tool names in order
    success_count: int
    failure_count: int
    last_seen: str
    context: Dict[str, Any]  # Additional context like entity types, IDs, etc.


@dataclass
class ErrorPattern:
    """Represents a parsed error pattern with workflow suggestions."""
    error_signature: str  # Unique identifier for this error type
    error_message: str
    suggested_prerequisite: Optional[str]
    suggested_action: str
    confidence: float
    examples: List[str]


class EnterpriseErrorParser:
    """Parses enterprise-specific error patterns to extract workflow hints."""
    
    def __init__(self):
        self.error_patterns = self._initialize_error_patterns()
    
    def _initialize_error_patterns(self) -> List[ErrorPattern]:
        """Initialize known enterprise error patterns."""
        return [
            ErrorPattern(
                error_signature="missing_release_id",
                error_message="Invalid data for the field releaseId",
                suggested_prerequisite="release_order",
                suggested_action="Release the order before attempting to ship",
                confidence=0.95,
                examples=["Entity Validation Error Occurred for orderEvent"]
            ),
            ErrorPattern(
                error_signature="order_not_allocated",
                error_message="Order must be allocated before",
                suggested_prerequisite="allocate_order",
                suggested_action="Allocate inventory to the order first",
                confidence=0.90,
                examples=["Cannot ship unallocated order"]
            ),
            ErrorPattern(
                error_signature="payment_not_authorized",
                error_message="Payment authorization required",
                suggested_prerequisite="trigger_payment_processing",
                suggested_action="Process payment authorization before proceeding",
                confidence=0.85,
                examples=["Payment must be authorized before fulfillment"]
            ),
            ErrorPattern(
                error_signature="invalid_order_status",
                error_message="Invalid order status for operation",
                suggested_prerequisite=None,
                suggested_action="Check order status and ensure proper sequence",
                confidence=0.80,
                examples=["Order status does not allow this operation"]
            )
        ]
    
    def parse_error(self, error_response: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Parse an API error response to extract workflow suggestions.
        
        Args:
            error_response: The error response from make_api_request
            
        Returns:
            Dict with workflow suggestions or None if no pattern matched
        """
        if not error_response.get("error"):
            return None
        
        error_body = error_response["error"].get("body", {})
        error_text = ""
        
        # Extract error text from various possible formats
        if isinstance(error_body, dict):
            error_text = str(error_body.get("message", ""))
            if not error_text:
                error_text = str(error_body.get("error", ""))
            if not error_text:
                error_text = str(error_body)
        else:
            error_text = str(error_body)
        
        # Try to match against known patterns
        for pattern in self.error_patterns:
            if self._matches_pattern(error_text, pattern):
                return {
                    "workflow_suggestion": {
                        "error_type": pattern.error_signature,
                        "suggested_prerequisite": pattern.suggested_prerequisite,
                        "suggested_action": pattern.suggested_action,
                        "confidence": pattern.confidence,
                        "original_error": error_text
                    }
                }
        
        # If no specific pattern matches, try generic parsing
        return self._generic_error_analysis(error_text)
    
    def _matches_pattern(self, error_text: str, pattern: ErrorPattern) -> bool:
        """Check if error text matches a known pattern."""
        error_lower = error_text.lower()
        
        # Check main error message
        if pattern.error_message.lower() in error_lower:
            return True
        
        # Check examples
        for example in pattern.examples:
            if example.lower() in error_lower:
                return True
        
        return False
    
    def _generic_error_analysis(self, error_text: str) -> Optional[Dict[str, Any]]:
        """Attempt generic analysis of unknown error patterns."""
        error_lower = error_text.lower()
        
        # Look for common workflow-related keywords
        if any(keyword in error_lower for keyword in ["release", "allocat", "authoriz", "confirm"]):
            return {
                "workflow_suggestion": {
                    "error_type": "potential_workflow_dependency",
                    "suggested_prerequisite": None,
                    "suggested_action": "This error may indicate a missing workflow step. Check if order needs to be released, allocated, or confirmed first.",
                    "confidence": 0.60,
                    "original_error": error_text
                }
            }
        
        return None


class WorkflowPatternLearner:
    """Learns and stores workflow patterns from actual API execution results."""
    
    def __init__(self, storage_path: Optional[Path] = None):
        self.storage_path = storage_path or Path(__file__).parent.parent.parent / "workflow_patterns.json"
        self.patterns: Dict[str, WorkflowPattern] = self._load_patterns()
        self.error_parser = EnterpriseErrorParser()
    
    def _load_patterns(self) -> Dict[str, WorkflowPattern]:
        """Load existing workflow patterns from storage."""
        if not self.storage_path.exists():
            return {}
        
        try:
            with open(self.storage_path, 'r') as f:
                data = json.load(f)
            
            patterns = {}
            for key, pattern_data in data.items():
                patterns[key] = WorkflowPattern(**pattern_data)
            
            logger.info(f"Loaded {len(patterns)} workflow patterns from {self.storage_path}")
            return patterns
            
        except Exception as e:
            logger.error(f"Failed to load workflow patterns: {e}")
            return {}
    
    def _save_patterns(self) -> None:
        """Save current workflow patterns to storage."""
        try:
            # Convert patterns to serializable format
            data = {}
            for key, pattern in self.patterns.items():
                data[key] = asdict(pattern)
            
            # Ensure directory exists
            self.storage_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(self.storage_path, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"Saved {len(self.patterns)} workflow patterns to {self.storage_path}")
            
        except Exception as e:
            logger.error(f"Failed to save workflow patterns: {e}")
    
    def record_success(self, tool_sequence: List[str], context: Dict[str, Any] = None) -> None:
        """Record a successful workflow sequence."""
        if len(tool_sequence) < 2:
            return  # Single tool calls don't constitute a workflow
        
        pattern_key = " -> ".join(tool_sequence)
        current_time = datetime.now().isoformat()
        
        if pattern_key in self.patterns:
            self.patterns[pattern_key].success_count += 1
            self.patterns[pattern_key].last_seen = current_time
            if context:
                self.patterns[pattern_key].context.update(context)
        else:
            self.patterns[pattern_key] = WorkflowPattern(
                sequence=tool_sequence,
                success_count=1,
                failure_count=0,
                last_seen=current_time,
                context=context or {}
            )
        
        self._save_patterns()
        logger.info(f"Recorded successful workflow: {pattern_key}")
    
    def record_failure(self, attempted_tool: str, previous_tools: List[str], error_response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Record a workflow failure and return enhanced error information.
        
        Args:
            attempted_tool: The tool that failed
            previous_tools: List of tools executed before the failure
            error_response: The original error response
            
        Returns:
            Enhanced error response with workflow suggestions
        """
        # Parse the error for workflow hints
        workflow_suggestion = self.error_parser.parse_error(error_response)
        
        # Record the failure pattern
        if previous_tools:
            failed_sequence = previous_tools + [attempted_tool]
            pattern_key = " -> ".join(failed_sequence)
            
            if pattern_key in self.patterns:
                self.patterns[pattern_key].failure_count += 1
            else:
                self.patterns[pattern_key] = WorkflowPattern(
                    sequence=failed_sequence,
                    success_count=0,
                    failure_count=1,
                    last_seen=datetime.now().isoformat(),
                    context={"error": str(error_response.get("error", {}))}
                )
            
            self._save_patterns()
        
        # Enhance the error response with workflow suggestions
        enhanced_response = error_response.copy()
        if workflow_suggestion:
            enhanced_response.update(workflow_suggestion)
        
        # Add suggestions based on learned patterns
        suggestions = self._get_workflow_suggestions(attempted_tool, previous_tools)
        if suggestions:
            if "workflow_suggestion" not in enhanced_response:
                enhanced_response["workflow_suggestion"] = {}
            enhanced_response["workflow_suggestion"]["learned_patterns"] = suggestions
        
        return enhanced_response
    
    def _get_workflow_suggestions(self, attempted_tool: str, previous_tools: List[str]) -> List[Dict[str, Any]]:
        """Get workflow suggestions based on learned patterns."""
        suggestions = []
        
        # Look for successful patterns that end with the attempted tool
        for pattern_key, pattern in self.patterns.items():
            if (pattern.sequence[-1] == attempted_tool and 
                pattern.success_count > 0 and
                pattern.sequence != previous_tools + [attempted_tool]):
                
                # Calculate confidence based on success rate
                total_attempts = pattern.success_count + pattern.failure_count
                confidence = pattern.success_count / total_attempts if total_attempts > 0 else 0
                
                if confidence > 0.5:  # Only suggest patterns with >50% success rate
                    suggestions.append({
                        "suggested_sequence": pattern.sequence,
                        "confidence": confidence,
                        "success_count": pattern.success_count,
                        "description": f"Try sequence: {' -> '.join(pattern.sequence)}"
                    })
        
        # Sort by confidence and success count
        suggestions.sort(key=lambda x: (x["confidence"], x["success_count"]), reverse=True)
        return suggestions[:3]  # Return top 3 suggestions
    
    def get_next_step_suggestions(self, current_sequence: List[str]) -> List[Dict[str, Any]]:
        """Suggest next steps based on current workflow sequence."""
        suggestions = []
        
        for pattern_key, pattern in self.patterns.items():
            if (len(pattern.sequence) > len(current_sequence) and
                pattern.sequence[:len(current_sequence)] == current_sequence and
                pattern.success_count > 0):
                
                next_step = pattern.sequence[len(current_sequence)]
                total_attempts = pattern.success_count + pattern.failure_count
                confidence = pattern.success_count / total_attempts
                
                suggestions.append({
                    "next_step": next_step,
                    "full_sequence": pattern.sequence,
                    "confidence": confidence,
                    "success_count": pattern.success_count
                })
        
        # Sort by confidence and success count
        suggestions.sort(key=lambda x: (x["confidence"], x["success_count"]), reverse=True)
        return suggestions[:5]  # Return top 5 suggestions


# Global instance for use across the application
workflow_learner = WorkflowPatternLearner()
