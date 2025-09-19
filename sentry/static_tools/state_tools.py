"""
State management tools for Project Sentry.
Provides MCP tools for session-based state operations.
"""

from typing import Any, Optional
from pydantic import BaseModel, Field
import logging
from ..core.state import StateStore

logger = logging.getLogger(__name__)


class SetValueParams(BaseModel):
    """Parameters for setting a state value."""
    session_id: str = Field(..., description="Unique session identifier")
    key: str = Field(..., description="Key to store the value under")
    value: Any = Field(..., description="Value to store (can be any JSON-serializable type)")


class GetValueParams(BaseModel):
    """Parameters for getting a state value."""
    session_id: str = Field(..., description="Unique session identifier")
    key: str = Field(..., description="Key to retrieve the value for")


class ClearSessionParams(BaseModel):
    """Parameters for clearing a session."""
    session_id: str = Field(..., description="Unique session identifier")


def state_setValue(params: SetValueParams) -> dict:
    """
    Store a value in the session's state store.
    
    This tool allows you to persist data across multiple API calls within the same test session.
    Use this to store important values like user IDs, order IDs, or any other data you need
    to reference in subsequent API calls.
    """
    try:
        state_store = StateStore()
        state_store.set_value(params.session_id, params.key, params.value)
        
        logger.info(f"Set state value: {params.key} for session {params.session_id}")
        
        return {
            "success": True,
            "message": f"Successfully stored {params.key} in session {params.session_id}",
            "session_id": params.session_id,
            "key": params.key
        }
    except Exception as e:
        logger.error(f"Failed to set state value: {e}")
        return {
            "success": False,
            "error": str(e),
            "session_id": params.session_id,
            "key": params.key
        }


def state_getValue(params: GetValueParams) -> dict:
    """
    Retrieve a value from the session's state store.
    
    Use this tool to get values that were previously stored using state_setValue.
    This is essential for chaining API calls that depend on data from previous calls.
    """
    try:
        state_store = StateStore()
        value = state_store.get_value(params.session_id, params.key)
        
        logger.info(f"Retrieved state value: {params.key} for session {params.session_id}")
        
        return {
            "success": True,
            "session_id": params.session_id,
            "key": params.key,
            "value": value,
            "found": value is not None
        }
    except Exception as e:
        logger.error(f"Failed to get state value: {e}")
        return {
            "success": False,
            "error": str(e),
            "session_id": params.session_id,
            "key": params.key
        }


def state_clear(params: ClearSessionParams) -> dict:
    """
    Clear all stored values for a specific session.
    
    Use this tool to clean up session data when a test is complete or when you want
    to start fresh within the same session.
    """
    try:
        state_store = StateStore()
        state_store.clear_session(params.session_id)
        
        logger.info(f"Cleared session: {params.session_id}")
        
        return {
            "success": True,
            "message": f"Successfully cleared session {params.session_id}",
            "session_id": params.session_id
        }
    except Exception as e:
        logger.error(f"Failed to clear session: {e}")
        return {
            "success": False,
            "error": str(e),
            "session_id": params.session_id
        }
